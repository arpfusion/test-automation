import json
import sys
import argparse
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from create_bug import (
    create_bug,
    link_bug_to_issue,
    link_bug_to_test_case,
    resolve_bug_issue_id,
    set_reporter,
    get_authenticated_account_id,
)

load_dotenv()


def process_bug(json_file_path, account_id=None, dry_run=False):
    """Process a single bug JSON file through all phases.

    Solution 1: accepts pre-resolved account_id — no internal /myself call.
    Solution 2: resolves the bug's numeric Jira ID once after Phase 1 and reuses
                it across all Phase 3 TC link calls.
    Solution 3: Phase 2 and Phase 3 links posted in parallel via ThreadPoolExecutor;
                dry_run validates without making any API calls.

    Args:
        json_file_path (str): Path to the bug JSON file.
        account_id (str | None): Pre-resolved Atlassian account ID for reporter assignment.
        dry_run (bool): If True, validate the JSON file but make no API calls.

    Returns:
        str | None: The created bug key on success, None on failure.
    """
    with open(json_file_path, 'r') as f:
        data = json.load(f)

    summary = data.get('fields', {}).get('summary', os.path.basename(json_file_path))

    print(f"\n{'='*70}")
    print(f"{'[DRY-RUN] ' if dry_run else ''}Processing: {summary}")
    print(f"{'='*70}")

    if dry_run:
        linked_issues = data.get('linkedIssues', [])
        linked_tcs = data.get('linkedTestCases', [])
        print(f"  \u2714 fields keys    : {list(data.get('fields', {}).keys())}")
        print(f"  \u2714 linked issues  : {len(linked_issues)}")
        print(f"  \u2714 linked TCs     : {len(linked_tcs)}")
        return None

    # Solution 1: pass pre-resolved account_id — no redundant /myself call
    print("\n\U0001f539 Setting reporter...")
    set_reporter(data, account_id)

    # Phase 1: Create the bug
    print("\n\U0001f539 Phase 1: Creating bug in Jira...")
    try:
        bug_key = create_bug(data)
    except Exception as e:
        print(f"\u274c Phase 1 failed: {e}")
        return None

    # Solution 2: resolve bug numeric ID once — reused by all Phase 3 TC link calls
    linked_test_cases = [tc for tc in data.get('linkedTestCases', []) if tc]
    bug_issue_id = None
    if linked_test_cases:
        bug_issue_id = resolve_bug_issue_id(bug_key)
        if not bug_issue_id:
            print(f"\u26a0\ufe0f  Could not resolve numeric ID for {bug_key} \u2014 TC links will be skipped")

    # Solution 3: fire Phase 2 + Phase 3 links in parallel
    linked_issues = [lnk for lnk in data.get('linkedIssues', []) if lnk.get('issueKey')]

    futures = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        if linked_issues:
            print(f"\n\U0001f539 Phase 2: Linking to {len(linked_issues)} related issue(s)...")
            for lnk in linked_issues:
                f = pool.submit(
                    link_bug_to_issue, bug_key, lnk['issueKey'], lnk.get('type', 'relates to')
                )
                futures[f] = f"issue:{lnk['issueKey']}"
        else:
            print("\n\u26a0\ufe0f  Phase 2: No linked issues specified \u2014 skipping.")

        if linked_test_cases and bug_issue_id:
            print(f"\n\U0001f539 Phase 3: Linking to {len(linked_test_cases)} test case(s)...")
            for tc_key in linked_test_cases:
                f = pool.submit(link_bug_to_test_case, bug_key, tc_key, bug_issue_id)
                futures[f] = f"tc:{tc_key}"
        elif not linked_test_cases:
            print("\n\u26a0\ufe0f  Phase 3: No linked test cases specified \u2014 skipping.")

        for future in as_completed(futures):
            label = futures[future]
            try:
                future.result()
            except Exception as e:
                print(f"\u26a0\ufe0f  Link failed [{label}]: {e}")

    print(f"\n\u2705 Completed: {bug_key}")
    return bug_key


def process_all_for_story(story_key, yes=False, dry_run=False):
    """Find all generated bug JSON files for a Jira story, confirm, then post them all.

    Solution 1: resolves the authenticated user once and passes account_id to every
                process_bug() call instead of re-calling /myself per bug.
    Solution 3: --yes skips the interactive prompt for CI/automated pipelines;
                --dry-run validates JSON files without making any API calls.
    """
    folder = 'generated_bugs'
    prefix = story_key.upper()
    files = sorted([
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.upper().startswith(prefix) and f.endswith('.json')
    ])

    if not files:
        print(f"No bug files found in '{folder}/' for {story_key}.")
        sys.exit(1)

    print(f"\nFound {len(files)} bug(s) for {story_key}:")
    for f in files:
        print(f"  \u2022 {f}")

    if dry_run:
        print("\n\u26a1 Dry-run mode: validating files only, no API calls will be made.")

    # Solution 1: resolve once — passed into every process_bug() call
    account_id, display_name = get_authenticated_account_id()
    if account_id:
        print(f"\U0001f464 Authenticated as: {display_name} ({account_id})")
    else:
        print("\u26a0\ufe0f  Could not resolve Atlassian user \u2014 reporter will not be set")

    # Solution 3: --yes bypasses prompt for CI/automated pipelines
    if not yes and not dry_run:
        answer = input(f"\nPost all {len(files)} bug(s) to Jira? (y/n): ").strip().lower()
        if answer != 'y':
            print("Aborted.")
            sys.exit(0)

    created = []
    failed = []
    for f in files:
        try:
            key = process_bug(f, account_id=account_id, dry_run=dry_run)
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
        print(f"\u2705 Done! {len(created)}/{len(files)} bug(s) posted:")
        for k in sorted(created):
            print(f"  \u2022 {k}")
        if failed:
            print(f"\n\u274c {len(failed)} file(s) failed:")
            for f in failed:
                print(f"  \u2022 {f}")


if __name__ == "__main__":
    # Solution 3: argparse replaces positional-only sys.argv — adds --yes and --dry-run
    parser = argparse.ArgumentParser(
        description="Create and post Jira bugs from generated JSON files."
    )
    parser.add_argument(
        'target',
        help="Jira story key (e.g. FUSION-5343) or path to a single .json bug file"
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
    args = parser.parse_args()

    if not args.target.endswith('.json'):
        process_all_for_story(args.target, yes=args.yes, dry_run=args.dry_run)
    else:
        account_id, display_name = get_authenticated_account_id()
        if account_id:
            print(f"\U0001f464 Authenticated as: {display_name} ({account_id})")
        process_bug(args.target, account_id=account_id, dry_run=args.dry_run)
