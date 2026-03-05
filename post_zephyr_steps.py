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
def post_test_steps(test_case_key, steps_data):
    """Post test steps to a Zephyr Scale test case.

    Returns:
        dict: The API response JSON.

    Raises:
        ValueError: If the steps payload is missing or empty.
        RuntimeError: If the API returns a failure status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    url = f"https://api.zephyrscale.smartbear.com/v2/testcases/{test_case_key}/teststeps"

    headers = {
        "Authorization": f"Bearer {os.getenv('ZEPHYR_TOKEN')}",
        "Content-Type": "application/json"
    }

    # Validate payload — raise so the caller gets a structured error
    if "items" not in steps_data or not steps_data["items"]:
        raise ValueError("Invalid payload: 'items' array missing or empty.")

    payload = {
        "mode": "OVERWRITE",
        "items": steps_data["items"]
    }

    print("Sending payload:")
    print(json.dumps(payload, indent=2))

    response = requests.post(url, headers=headers, json=payload)

    if response.ok:
        print(f"✅ Steps successfully added to {test_case_key}")
        return response.json()
    else:
        raise RuntimeError(f"Failed to post steps to {test_case_key}: {response.status_code} - {response.text}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python post_zephyr_steps.py <TEST_CASE_KEY> '<JSON_SCRIPT_DATA>'")
        sys.exit(1)

    case_key = sys.argv[1]
    arg = sys.argv[2]

    # Accept either JSON string or file path
    if arg.endswith('.json'):
        with open(arg, 'r') as f:
            script_json = json.load(f)
    else:
        # Join in case the shell split the JSON string
        raw_json = " ".join(sys.argv[2:])
        script_json = json.loads(raw_json)
    
    post_test_steps(case_key, script_json)