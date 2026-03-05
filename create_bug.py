import requests
import os
import sys
import json
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

load_dotenv()


@retry(
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def create_bug(bug_data):
    """Create a bug in Jira using the REST API v3.

    Returns:
        str: The new bug key (e.g. 'FUSION-1234').

    Raises:
        RuntimeError: If the API returns a non-201 status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    host = os.getenv('ATLASSIAN_HOST')
    email = os.getenv('ATLASSIAN_EMAIL')
    token = os.getenv('ATLASSIAN_TOKEN')

    url = f"https://{host}/rest/api/3/issue"
    headers = {"Content-Type": "application/json"}
    payload = {"fields": bug_data["fields"]}

    response = requests.post(url, headers=headers, json=payload, auth=(email, token))

    if response.status_code == 201:
        bug_key = response.json().get('key')
        print(f"\u2705 Bug Created: {bug_key}")
        return bug_key
    else:
        raise RuntimeError(f"Failed to create bug: {response.status_code} - {response.text}")


@retry(
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def link_bug_to_issue(bug_key, linked_issue_key, link_type="is caused by"):
    """Link the created bug to another Jira issue (e.g. the originating user story).

    Raises:
        RuntimeError: If the API returns a failure status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    host = os.getenv('ATLASSIAN_HOST')
    email = os.getenv('ATLASSIAN_EMAIL')
    token = os.getenv('ATLASSIAN_TOKEN')

    url = f"https://{host}/rest/api/3/issueLink"
    headers = {"Content-Type": "application/json"}
    payload = {
        "type": {"name": link_type},
        "inwardIssue": {"key": bug_key},
        "outwardIssue": {"key": linked_issue_key},
    }

    response = requests.post(url, headers=headers, json=payload, auth=(email, token))

    if response.status_code == 201:
        print(f"\u2705 {bug_key} linked to {linked_issue_key} (type: {link_type})")
    else:
        raise RuntimeError(
            f"Failed to link {bug_key} to {linked_issue_key}: {response.status_code} - {response.text}"
        )


def resolve_bug_issue_id(bug_key):
    """Resolve a bug key to its numeric Jira issue ID.

    Call this ONCE after Phase 1 and pass the result to all link_bug_to_test_case()
    calls to avoid a redundant Jira API lookup per linked test case.

    Returns:
        int | None: The numeric issue ID, or None on failure.
    """
    host = os.getenv('ATLASSIAN_HOST')
    email = os.getenv('ATLASSIAN_EMAIL')
    token = os.getenv('ATLASSIAN_TOKEN')
    url = f"https://{host}/rest/api/3/issue/{bug_key}?fields=id"
    response = requests.get(url, auth=(email, token))
    if response.ok:
        return int(response.json()['id'])
    print(f"\u26a0\ufe0f  Could not resolve issue ID for {bug_key}: {response.status_code}")
    return None


@retry(
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def link_bug_to_test_case(bug_key, test_case_key, bug_issue_id):
    """Link a Zephyr Scale test case to the created bug as a defect.

    Solution 2: accepts pre-resolved bug_issue_id so the caller can resolve it once
    and reuse it across all TC links, eliminating N redundant Jira ID lookups.

    Args:
        bug_key (str): The Jira bug key (e.g. 'FUSION-1234'), used for logging only.
        test_case_key (str): The Zephyr test case key to link.
        bug_issue_id (int): Pre-resolved numeric Jira issue ID — call resolve_bug_issue_id() once.

    Raises:
        RuntimeError: If ZEPHYR_TOKEN is not set or the API returns a failure status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    zephyr_token = os.getenv('ZEPHYR_TOKEN')
    if not zephyr_token:
        raise RuntimeError("ZEPHYR_TOKEN not set \u2014 cannot link test case")

    zephyr_url = f"https://api.zephyrscale.smartbear.com/v2/testcases/{test_case_key}/links/issues"
    headers = {
        "Authorization": f"Bearer {zephyr_token}",
        "Content-Type": "application/json",
    }

    response = requests.post(zephyr_url, headers=headers, json={"issueId": bug_issue_id})

    if response.ok:
        print(f"\u2705 {test_case_key} linked to bug {bug_key}")
    else:
        raise RuntimeError(
            f"Failed to link {test_case_key} to {bug_key}: {response.status_code} - {response.text}"
        )


def get_authenticated_account_id():
    """Get the account ID and display name of the authenticated Atlassian user.

    Returns:
        tuple[str | None, str]: (accountId, displayName)
    """
    host = os.getenv('ATLASSIAN_HOST')
    email = os.getenv('ATLASSIAN_EMAIL')
    token = os.getenv('ATLASSIAN_TOKEN')
    url = f"https://{host}/rest/api/3/myself"
    response = requests.get(url, auth=(email, token))
    if response.ok:
        data = response.json()
        return data.get('accountId'), data.get('displayName', '')
    print(f"\u26a0\ufe0f  Could not retrieve Atlassian user info: {response.status_code}")
    return None, ''


def set_reporter(bug_data, account_id):
    """Inject the given accountId as the reporter in the bug payload.

    Solution 1: accepts the pre-resolved account_id as a parameter instead of
    making an internal /myself API call, eliminating the duplicate auth lookup.

    Must be called BEFORE create_bug() so the reporter is set at creation time.
    Does NOT set the assignee — assignee is left unassigned by default.
    """
    if account_id:
        bug_data.setdefault('fields', {})['reporter'] = {'accountId': account_id}
        print(f"\U0001f464 Reporter set to account {account_id}")
    else:
        print("\u26a0\ufe0f  Could not set reporter \u2014 no account ID provided")
    return bug_data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python create_bug.py <bug_file.json>")
        sys.exit(1)

    arg = sys.argv[1]
    if arg.endswith('.json'):
        with open(arg, 'r') as f:
            bug_json = json.load(f)
    else:
        bug_json = json.loads(arg)

    # Solution 1: resolve once, pass to set_reporter
    account_id, display_name = get_authenticated_account_id()
    if account_id:
        print(f"\U0001f464 Authenticated as: {display_name} ({account_id})")

    set_reporter(bug_json, account_id)

    try:
        bug_key = create_bug(bug_json)
    except Exception as e:
        print(f"\u274c {e}")
        sys.exit(1)

    # Solution 2: resolve bug ID once for all TC links
    bug_issue_id = resolve_bug_issue_id(bug_key)

    linked_issues = bug_json.get('linkedIssues', [])
    for link in linked_issues:
        link_type = link.get('type', 'relates to')
        issue_key = link.get('issueKey')
        if issue_key:
            try:
                link_bug_to_issue(bug_key, issue_key, link_type)
            except Exception as e:
                print(f"\u26a0\ufe0f  Could not link to {issue_key}: {e}")

    linked_test_cases = bug_json.get('linkedTestCases', [])
    if bug_issue_id:
        for tc_key in linked_test_cases:
            if tc_key:
                try:
                    link_bug_to_test_case(bug_key, tc_key, bug_issue_id)
                except Exception as e:
                    print(f"\u26a0\ufe0f  Could not link to {tc_key}: {e}")
