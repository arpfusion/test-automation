"""
Fetch Jira tickets from the FUSION project assigned to the authenticated user,
group them by status, and email a daily report at 8:30 AM EST (Mon-Fri).

Usage:
    # Run once (fetch + print + email immediately):
    python fetch_jira_tickets.py --once

    # Start the scheduler (auto-runs Mon-Fri at 8:30 AM EST):
    python fetch_jira_tickets.py
"""

import os
import sys
import json
import argparse
import requests
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────
ATLASSIAN_HOST = os.getenv("ATLASSIAN_HOST")
ATLASSIAN_EMAIL = os.getenv("ATLASSIAN_EMAIL")
ATLASSIAN_TOKEN = os.getenv("ATLASSIAN_TOKEN")

JIRA_PROJECT = "FUSION"
REPORT_FILE = os.path.join(os.path.dirname(__file__), "jira_report.html")


# ──────────────────────────────────────────────
# Jira helpers
# ──────────────────────────────────────────────
def get_current_user_account_id():
    """Return (accountId, displayName) for the authenticated user."""
    url = f"https://{ATLASSIAN_HOST}/rest/api/3/myself"
    resp = requests.get(url, auth=(ATLASSIAN_EMAIL, ATLASSIAN_TOKEN))
    resp.raise_for_status()
    data = resp.json()
    return data["accountId"], data.get("displayName", ATLASSIAN_EMAIL)


def fetch_tickets(account_id):
    """
    Fetch all FUSION tickets where the user is in the 'Tested By:' field,
    excluding Done tickets.
    Returns a list of issue dicts.
    """
    jql = (
        f'project = "{JIRA_PROJECT}" '
        f'AND "Tested By:" = "{account_id}" '
        f'AND status != "Done" '
        f"ORDER BY status ASC, updated DESC"
    )
    url = f"https://{ATLASSIAN_HOST}/rest/api/3/search/jql"
    headers = {"Content-Type": "application/json"}

    all_issues = []
    start_at = 0
    max_results = 100

    while True:
        params = {
            "jql": jql,
            "startAt": start_at,
            "maxResults": max_results,
            "fields": "summary,status,priority,issuetype,updated,created,assignee",
        }
        resp = requests.get(
            url, headers=headers, params=params,
            auth=(ATLASSIAN_EMAIL, ATLASSIAN_TOKEN),
        )
        resp.raise_for_status()
        data = resp.json()
        issues = data.get("issues", [])
        all_issues.extend(issues)

        if start_at + max_results >= data.get("total", 0):
            break
        start_at += max_results

    return all_issues


def group_by_status(issues):
    """Group issues into {status_name: [issue, ...]}."""
    grouped = defaultdict(list)
    for issue in issues:
        status = issue["fields"]["status"]["name"]
        grouped[status].append(issue)
    return dict(grouped)


# ──────────────────────────────────────────────
# Report generators
# ──────────────────────────────────────────────
def build_console_report(grouped, display_name, total):
    """Return a human-readable plain-text report."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"\n{'=' * 70}",
        f"  FUSION Jira Tickets for: {display_name}",
        f"  Generated: {now}    Total tickets: {total}",
        f"{'=' * 70}",
    ]
    for status, issues in grouped.items():
        lines.append(f"\n  [{status}]  ({len(issues)} ticket{'s' if len(issues) != 1 else ''})")
        lines.append(f"  {'-' * 50}")
        for iss in issues:
            key = iss["key"]
            summary = iss["fields"]["summary"]
            priority = iss["fields"].get("priority", {}).get("name", "N/A")
            issue_type = iss["fields"].get("issuetype", {}).get("name", "")
            updated = iss["fields"].get("updated", "")[:10]
            lines.append(f"    {key:<14} [{issue_type}] [{priority}]  {summary}")
            lines.append(f"{'':>18}Updated: {updated}   https://{ATLASSIAN_HOST}/browse/{key}")
    lines.append(f"\n{'=' * 70}\n")
    return "\n".join(lines)


def build_html_report(grouped, display_name, total):
    """Return an HTML email body."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    status_colors = {
        "To Do": "#4a6785",
        "In Progress": "#0052cc",
        "In Review": "#ff991f",
        "QA": "#6554c0",
        "Ready for QA": "#6554c0",
        "Done": "#36b37e",
        "Closed": "#36b37e",
        "Blocked": "#de350b",
    }

    rows = ""
    for status, issues in grouped.items():
        color = status_colors.get(status, "#6b778c")
        rows += f"""
        <tr style="background:#f4f5f7;">
            <td colspan="5" style="padding:10px 12px; font-size:15px; font-weight:bold;">
                <span style="background:{color}; color:#fff; padding:3px 10px; border-radius:4px;">
                    {status}
                </span>
                &nbsp; {len(issues)} ticket{'s' if len(issues) != 1 else ''}
            </td>
        </tr>"""
        for iss in issues:
            key = iss["key"]
            summary = iss["fields"]["summary"]
            priority = iss["fields"].get("priority", {}).get("name", "N/A")
            issue_type = iss["fields"].get("issuetype", {}).get("name", "")
            updated = iss["fields"].get("updated", "")[:10]
            link = f"https://{ATLASSIAN_HOST}/browse/{key}"
            rows += f"""
        <tr>
            <td style="padding:6px 12px;"><a href="{link}" style="color:#0052cc;">{key}</a></td>
            <td style="padding:6px 12px;">{issue_type}</td>
            <td style="padding:6px 12px;">{summary}</td>
            <td style="padding:6px 12px; text-align:center;">{priority}</td>
            <td style="padding:6px 12px; text-align:center;">{updated}</td>
        </tr>"""

    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #172b4d;">
        <h2 style="color:#0052cc;">FUSION Jira Tickets — {display_name}</h2>
        <p style="color:#6b778c;">Report generated: {now} &nbsp;|&nbsp; Total tickets: <b>{total}</b></p>
        <table style="border-collapse:collapse; width:100%; font-size:13px;" border="1" bordercolor="#dfe1e6">
            <thead>
                <tr style="background:#0052cc; color:#fff;">
                    <th style="padding:8px 12px; text-align:left;">Key</th>
                    <th style="padding:8px 12px; text-align:left;">Type</th>
                    <th style="padding:8px 12px; text-align:left;">Summary</th>
                    <th style="padding:8px 12px; text-align:center;">Priority</th>
                    <th style="padding:8px 12px; text-align:center;">Updated</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br>
        <p style="font-size:11px; color:#97a0af;">
            This is an automated daily report. To stop it, terminate the scheduler process.
        </p>
    </body>
    </html>"""
    return html


# ──────────────────────────────────────────────
# Main routine
# ──────────────────────────────────────────────
def run_report():
    """Fetch tickets, print report, save HTML, and email."""
    print(f"\n🔄  Fetching FUSION tickets at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ...")

    account_id, display_name = get_current_user_account_id()
    issues = fetch_tickets(account_id)
    grouped = group_by_status(issues)

    # Console output
    console = build_console_report(grouped, display_name, len(issues))
    print(console)

    # Save HTML report to file
    html = build_html_report(grouped, display_name, len(issues))
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"📄  Report saved to {REPORT_FILE}")


# ──────────────────────────────────────────────
# Scheduler (Mon–Fri, 8:30 AM EST)
# ──────────────────────────────────────────────
def start_scheduler():
    """Run the report every weekday at 08:30 EST using the `schedule` library."""
    try:
        import schedule
        import time
        import pytz
    except ImportError:
        print("❌  Missing dependencies. Run:  pip install schedule pytz")
        sys.exit(1)

    est = pytz.timezone("US/Eastern")

    def should_run():
        """Only execute on weekdays."""
        now_est = datetime.now(est)
        if now_est.weekday() < 5:  # Mon=0 … Fri=4
            run_report()
        else:
            print(f"⏭️  Skipping — today is {now_est.strftime('%A')} (weekend)")

    # Schedule at 08:30 EST
    # `schedule` uses local time, so we compute the local equivalent of 08:30 EST
    schedule.every().day.at("08:30").do(should_run)

    # Adjust for timezone: set the scheduler timezone
    # schedule >= 1.2.0 supports .at("08:30", "US/Eastern")
    schedule.clear()
    schedule.every().day.at("08:30", "US/Eastern").do(should_run)

    print("🕣  Scheduler started — reports will run Mon–Fri at 8:30 AM EST.")
    print("    Press Ctrl+C to stop.\n")

    while True:
        schedule.run_pending()
        time.sleep(30)


# ──────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch FUSION Jira tickets grouped by status")
    parser.add_argument(
        "--once", action="store_true",
        help="Run the report once immediately and exit (no scheduling)",
    )
    args = parser.parse_args()

    if args.once:
        run_report()
    else:
        # Run once immediately, then start the scheduler
        run_report()
        start_scheduler()
