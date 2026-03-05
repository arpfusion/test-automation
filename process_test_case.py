import json
import sys
import argparse
import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

# Solution 1: import functions directly — no subprocess, no temp files
from create_zephyr_test import create_test_case
from post_zephyr_steps import post_test_steps

load_dotenv()


def resolve_jira_issue_id(issue_key):
    """Resolve a Jira issue key (e.g. FUSION-5343) to its numeric ID"""
    host = os.getenv('ATLASSIAN_HOST')
    email = os.getenv('ATLASSIAN_EMAIL')
    token = os.getenv('ATLASSIAN_TOKEN')
    url = f"https://{host}/rest/api/3/issue/{issue_key}?fields=id"
    response = requests.get(url, auth=(email, token))
    if response.ok:
        return int(response.json()['id'])
    else:
        print(f"⚠️  Could not resolve Jira issue ID for {issue_key}: {response.status_code} - {response.text}")
        return None

def get_atlassian_account_id():
    """Get the account ID of the authenticated Atlassian user"""
    host = os.getenv('ATLASSIAN_HOST')
    email = os.getenv('ATLASSIAN_EMAIL')
    token = os.getenv('ATLASSIAN_TOKEN')
    url = f"https://{host}/rest/api/3/myself"
    response = requests.get(url, auth=(email, token))
    if response.ok:
        account_id = response.json().get('accountId')
        display_name = response.json().get('displayName', '')
        return account_id, display_name
    else:
        print(f"⚠️  Could not retrieve Atlassian user info: {response.status_code} - {response.text}")
        return None, None

@retry(
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def set_test_case_owner(test_case_key, account_id):
    """Set the owner of a Zephyr test case to the given Atlassian account ID.

    Raises:
        RuntimeError: If the GET or PUT request returns a failure status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    url = f"https://api.zephyrscale.smartbear.com/v2/testcases/{test_case_key}"
    headers = {
        "Authorization": f"Bearer {os.getenv('ZEPHYR_TOKEN')}",
        "Content-Type": "application/json"
    }
    r = requests.get(url, headers=headers)
    if not r.ok:
        raise RuntimeError(f"Could not fetch {test_case_key} to set owner: {r.status_code} - {r.text}")
    data = r.json()
    data['owner'] = {'accountId': account_id}
    put = requests.put(url, headers=headers, json=data)
    if put.ok:
        print(f"✅ Owner set on {test_case_key}")
    else:
        raise RuntimeError(f"Failed to set owner on {test_case_key}: {put.status_code} - {put.text}")

@retry(
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def link_test_to_issue(test_case_key, issue_id):
    """Link a Zephyr test case to a Jira issue by numeric issue ID.

    Raises:
        RuntimeError: If the API returns a failure status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    url = f"https://api.zephyrscale.smartbear.com/v2/testcases/{test_case_key}/links/issues"
    headers = {
        "Authorization": f"Bearer {os.getenv('ZEPHYR_TOKEN')}",
        "Content-Type": "application/json"
    }
    response = requests.post(url, headers=headers, json={"issueId": issue_id})
    if response.ok:
        print(f"✅ {test_case_key} linked to Jira issue ID {issue_id}")
    else:
        raise RuntimeError(f"Failed to link {test_case_key}: {response.status_code} - {response.text}")

def process_test_case(json_file_path, issue_id=None, owner_account_id=None, dry_run=False):
    """Process a single test case JSON file: create metadata, attach steps, set owner, link to Jira.

    Solution 1: calls create_test_case() and post_test_steps() directly — no subprocess spawning,
                no temp files written to disk, no fragile stdout string parsing.

    Args:
        json_file_path (str): Path to the combined test case JSON file.
        issue_id (int | None): Pre-resolved numeric Jira issue ID to link the test case to.
                               Pass None to skip linking.
        owner_account_id (str | None): Atlassian account ID to assign as owner.
        dry_run (bool): If True, validate the JSON file but make no API calls.

    Returns:
        str | None: The created test case key on success, None on failure.
    """
    with open(json_file_path, 'r') as f:
        data = json.load(f)

    metadata = data['metadata']
    test_steps = data['testSteps']

    print(f"\n{'='*70}")
    print(f"{'[DRY Run] ' if dry_run else ''}Processing: {metadata['name']}")
    print(f"{'='*70}")

    if dry_run:
        step_count = len(test_steps.get('items', []))
        print(f"  \u2714 metadata keys : {list(metadata.keys())}")
        print(f"  \u2714 test steps     : {step_count} step(s)")
        return None

    # Phase 1: Create test case metadata (direct call — no subprocess, no temp file)
    print("\n\U0001f539 Phase 1: Creating test case metadata...")
    try:
        test_case_key = create_test_case(metadata)
    except Exception as e:
        print(f"\u274c Phase 1 failed: {e}")
        return None

    print(f"Test Case Key: {test_case_key}")

    # Phase 2: Attach test steps (direct call — no subprocess, no temp file)
    print(f"\n\U0001f539 Phase 2: Attaching test steps to {test_case_key}...")
    try:
        post_test_steps(test_case_key, test_steps)
    except Exception as e:
        print(f"\u274c Phase 2 failed: {e}")
        return None

    # Phase 3: Assign owner
    if owner_account_id:
        print(f"\n\U0001f539 Phase 3: Assigning owner to {test_case_key}...")
        try:
            set_test_case_owner(test_case_key, owner_account_id)
        except Exception as e:
            print(f"\u26a0\ufe0f  Phase 3 failed (owner not set): {e}")
    else:
        print(f"\u26a0\ufe0f  Skipping owner assignment: no account ID provided")

    # Phase 4: Link to Jira issue (pre-resolved ID — no per-test-case Jira lookup)
    if issue_id is not None:
        print(f"\n\U0001f539 Phase 4: Linking {test_case_key} to Jira issue ID {issue_id}...")
        try:
            link_test_to_issue(test_case_key, issue_id)
        except Exception as e:
            print(f"\u26a0\ufe0f  Phase 4 failed (link not created): {e}")

    print(f"\u2705 Completed: {test_case_key}")
    return test_case_key

def process_all_for_issue(jira_issue_key, yes=False, dry_run=False, max_workers=5):
    """Find all generated test case JSON files for a Jira issue, confirm once, then post them all.

    Solution 2: posts test cases in parallel via ThreadPoolExecutor.
    Solution 3: --yes skips the interactive prompt; --dry-run validates without API calls.
    Jira issue ID is resolved exactly once (outside the pool) rather than once per test case.

    Args:
        jira_issue_key (str): Jira issue key, e.g. 'FUSION-5343'.
        yes (bool): Skip the confirmation prompt.
        dry_run (bool): Validate files without making any API calls.
        max_workers (int): Maximum number of parallel worker threads.
    """
    folder = 'generated_testcases'
    prefix = jira_issue_key.upper()
    files = sorted([
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.upper().startswith(prefix) and f.endswith('.json')
    ])

    if not files:
        print(f"No test case files found in '{folder}/' for {jira_issue_key}.")
        sys.exit(1)

    print(f"\nFound {len(files)} test case(s) for {jira_issue_key}:")
    for f in files:
        print(f"  \u2022 {f}")

    if dry_run:
        print("\n\u26a1 Dry-run mode: validating files only, no API calls will be made.")

    # Resolve shared data once \u2014 outside the loop / thread pool
    account_id, display_name = get_atlassian_account_id()
    if account_id:
        print(f"\U0001f464 Authenticated as: {display_name} ({account_id})")
    else:
        print("\u26a0\ufe0f  Could not resolve Atlassian user \u2014 owner will not be set")

    # Solution 2: resolve Jira issue ID once (not once per test case inside the pool)
    issue_id = None
    if not dry_run:
        issue_id = resolve_jira_issue_id(jira_issue_key)
        if issue_id:
            print(f"\U0001f517 Jira issue ID resolved: {issue_id}")
        else:
            print(f"\u26a0\ufe0f  Could not resolve Jira issue ID \u2014 test cases will not be linked")

    # Solution 3: honour --yes flag to skip interactive prompt in CI/automated pipelines
    if not yes and not dry_run:
        answer = input(f"\nPost all {len(files)} test case(s) to Zephyr Scale and link to {jira_issue_key}? (y/n): ").strip().lower()
        if answer != 'y':
            print("Aborted.")
            sys.exit(0)

    created = []
    failed = []

    def worker(f):
        return process_test_case(f, issue_id=issue_id, owner_account_id=account_id, dry_run=dry_run)

    # Solution 2: post test cases in parallel
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_file = {executor.submit(worker, f): f for f in files}
        for future in as_completed(future_to_file):
            f = future_to_file[future]
            try:
                key = future.result()
                if key:
                    created.append(key)
                elif not dry_run:
                    failed.append(f)
            except Exception as e:
                print(f"\u274c Unexpected error processing {f}: {e}")
                failed.append(f)

    print(f"\n{'='*70}")
    if dry_run:
        print(f"\u26a1 Dry-run complete. {len(files)} file(s) validated (no API calls made).")
    else:
        print(f"\u2705 Done! {len(created)}/{len(files)} test case(s) posted and linked to {jira_issue_key}:")
        for k in sorted(created):
            print(f"  \u2022 {k}")
        if failed:
            print(f"\n\u274c {len(failed)} file(s) failed:")
            for f in failed:
                print(f"  \u2022 {f}")


if __name__ == "__main__":
    # Solution 3: argparse replaces positional-only sys.argv — adds --yes and --dry-run for CI compatibility
    parser = argparse.ArgumentParser(
        description="Create and post Zephyr Scale test cases from generated JSON files."
    )
    parser.add_argument(
        'target',
        help="Jira issue key (e.g. FUSION-5343) or path to a single .json test case file"
    )
    parser.add_argument(
        'jira_key',
        nargs='?',
        default=None,
        help="Jira issue key to link to (only used in single-file mode)"
    )
    parser.add_argument(
        '--yes', '-y',
        action='store_true',
        help="Skip the confirmation prompt (useful for CI / automated pipelines)"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Validate files without making any API calls"
    )
    parser.add_argument(
        '--workers',
        type=int,
        default=5,
        metavar='N',
        help="Max parallel workers for batch posting (default: 5)"
    )
    args = parser.parse_args()

    if not args.target.endswith('.json'):
        # Batch mode: all test cases for a Jira issue key
        process_all_for_issue(
            args.target,
            yes=args.yes,
            dry_run=args.dry_run,
            max_workers=args.workers,
        )
    else:
        # Single file mode (backward-compatible)
        account_id, display_name = get_atlassian_account_id()
        if account_id:
            print(f"\U0001f464 Authenticated as: {display_name} ({account_id})")
        issue_id = None
        if args.jira_key and not args.dry_run:
            issue_id = resolve_jira_issue_id(args.jira_key)
        process_test_case(
            args.target,
            issue_id=issue_id,
            owner_account_id=account_id,
            dry_run=args.dry_run,
        )

