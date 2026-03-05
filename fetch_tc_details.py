import os, requests
from dotenv import load_dotenv
load_dotenv()

headers = {'Authorization': f'Bearer {os.getenv("ZEPHYR_TOKEN")}'}
tc_key = 'TSA-T1291'

tc = requests.get(f'https://api.zephyrscale.smartbear.com/v2/testcases/{tc_key}', headers=headers).json()
steps = requests.get(f'https://api.zephyrscale.smartbear.com/v2/testcases/{tc_key}/teststeps', headers=headers).json()

print('Key:        ', tc.get('key'))
print('Name:       ', tc.get('name'))
print('Objective:  ', tc.get('objective'))
print('Precondition:', tc.get('precondition'))
print('Labels:     ', tc.get('labels'))
print()
print('--- TEST STEPS ---')
for i, step in enumerate(steps.get('values', []), 1):
    inline = step.get('inline', {})
    print(f'Step {i}:')
    print(f'  Description:     {inline.get("description")}')
    print(f'  Test Data:       {inline.get("testData")}')
    print(f'  Expected Result: {inline.get("expectedResult")}')
    print()
