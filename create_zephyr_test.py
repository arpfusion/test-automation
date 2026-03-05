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
def create_test_case(test_data):
    """Create a Zephyr Scale test case.

    Returns:
        str: The new test case key (e.g. 'FUSION-T123').

    Raises:
        RuntimeError: If the API returns a non-201 status.
        requests.exceptions.RequestException: On network errors (auto-retried up to 3x).
    """
    url = "https://api.zephyrscale.smartbear.com/v2/testcases"
    headers = {
        "Authorization": f"Bearer {os.getenv('ZEPHYR_TOKEN')}",
        "Content-Type": "application/json"
    }

    response = requests.post(url, headers=headers, json=test_data)

    if response.status_code == 201:
        key = response.json().get('key')
        print(f"✅ Test Case Created: {key}")
        return key
    else:
        raise RuntimeError(f"Failed to create test case: {response.status_code} - {response.text}")


if __name__ == "__main__":
    # Accept either JSON string or file path
    arg = sys.argv[1]
    if arg.endswith('.json'):
        with open(arg, 'r') as f:
            test_json = json.load(f)
    else:
        test_json = json.loads(arg)
    result_key = create_test_case(test_json)
    print(f"Success! Test Case Created: {result_key}")