# Zephyr Test AI — Setup Guide

Follow these steps in order before running the pipeline.

---

## Step 1 — Install the Atlassian MCP Extension in VS Code

The Atlassian MCP extension connects GitHub Copilot to your Jira and Confluence workspace, enabling the AI to read issue details and drive the test case workflow.

1. Open **VS Code**
2. Open the Extensions panel (`Ctrl+Shift+X`)
3. Search for **`Atlassian`**
4. Install the extension published by **Atlassian** (extension ID: `Atlassian.atlascode` or search `@mcp atlassian`)
5. Once installed, open the Command Palette (`Ctrl+Shift+P`) and run:
   ```
   Atlassian: Sign In
   ```
6. Complete the browser authentication flow using your Atlassian account

> The extension gives GitHub Copilot access to Jira issue descriptions, acceptance criteria, and linked resources — all used during test case generation.

---

## Step 2 — Install Python

Python 3.9 or higher is required to run the pipeline scripts.

### Windows

1. Go to [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Download the latest **Python 3.x** installer
3. Run the installer — **check "Add Python to PATH"** before clicking Install
4. Verify the installation:
   ```powershell
   python --version
   ```
   Expected output: `Python 3.x.x`

### Install pipeline dependencies

From the project folder, run:

```powershell
pip install requests python-dotenv
```

| Package | Purpose |
|---|---|
| `requests` | HTTP calls to the Zephyr Scale and Jira REST APIs |
| `python-dotenv` | Loads credentials from the `.env` file at runtime |

---

## Step 3 — Get Your API Tokens

The pipeline requires two API tokens stored in a `.env` file in the project root.

### 3a — Atlassian API Token

Used to authenticate against the Jira REST API (resolve issue IDs, look up your user account).

1. Go to [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click **Create API token**
3. Give it a label (e.g., `zephyr-test-ai`) and click **Create**
4. **Copy the token immediately** — it will not be shown again

### 3b — Zephyr Scale API Token

Used to create test cases, attach steps, set owners, and link issues in Zephyr Scale.

1. Log in to your Jira instance
2. Navigate to **Apps → Zephyr Scale → API Access Tokens**
3. Click **Create Access Token**
4. Give it a name and click **Create**
5. **Copy the token immediately** — it will not be shown again

---

## Step 4 — Create the `.env` File

Create a file named `.env` in the project root (same folder as `process_test_case.py`) and paste in your values:

```
ZEPHYR_TOKEN=<your Zephyr Scale API token>
ATLASSIAN_HOST=<your-org>.atlassian.net
ATLASSIAN_EMAIL=<your Atlassian account email>
ATLASSIAN_TOKEN=<your Atlassian API token>
```

**Example:**
```
ZEPHYR_TOKEN=eyJhbGciOiJIUzI1NiJ9...
ATLASSIAN_HOST=mycompany.atlassian.net
ATLASSIAN_EMAIL=jane.doe@mycompany.com
ATLASSIAN_TOKEN=ATATT3xFfGF0...
```

> **Security:** Never commit `.env` to source control. Add `.env` to your `.gitignore`.

---

## Step 5 — Verify Everything Works

Run this quick check to confirm your Atlassian credentials are valid:

```powershell
python -c "
import os, requests
from dotenv import load_dotenv
load_dotenv()
r = requests.get(f\"https://{os.getenv('ATLASSIAN_HOST')}/rest/api/3/myself\", auth=(os.getenv('ATLASSIAN_EMAIL'), os.getenv('ATLASSIAN_TOKEN')))
print('Status:', r.status_code)
print('Logged in as:', r.json().get('displayName'))
"
```

Expected output:
```
Status: 200
Logged in as: Your Name
```

---

## You're Ready

With setup complete, refer to `INSTRUCTIONS.md` for the full test case authoring guide and pipeline commands.

```powershell
# Post all test cases for a Jira issue
python process_test_case.py FUSION-XXXX

# Post a single test case and link it to Jira
python process_test_case.py generated_testcases\<file>.json FUSION-XXXX
```
