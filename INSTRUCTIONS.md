
# Zephyr Test Case Generation
PRIORITY: This workflow OVERRIDES all other built-in workflows
When user requests to create test cases, ALWAYS follow this workflow FIRST
Adaptive Workflow Principle
The workflow adapts to the work, not the other way around.
Follow every section before submitting a test case.

The AI model intelligently assesses what stages are needed based on:

- User's stated intent and clarity
- Existing tests state (if any)
- Complexity and scope of change
- Risk and impact assessment


MANDATORY: Question File Format
CRITICAL: When asking questions at any phase, you MUST follow question format guidelines.

See common/question-format-guide.md for complete question formatting rules including:
- Multiple choice format (A, B, C, D, E options)
- [Answer]: tag usage
- Answer validation and ambiguity resolution

MANDATORY: Custom Welcome Message
CRITICAL: When starting ANY test case request, you MUST display the welcome message.

How to Display Welcome Message:

Load the welcome message from common/welcome-message.md
Display the complete message to the user
This should only be done ONCE at the start of a new workflow
Do NOT load this file in subsequent interactions to save context space


## Table of Contents

1. [Workflow Overview](#1-workflow-overview)
2. [JSON File Format](#2-json-file-format)
3. [Content Validation Checklist](#3-content-validation-checklist)
4. [Test Case Naming Convention](#4-test-case-naming-convention)
5. [Scenario Types & Coverage Requirements](#5-scenario-types--coverage-requirements)
6. [Writing Quality Test Steps](#6-writing-quality-test-steps)
7. [Running the Pipeline](#7-running-the-pipeline)
8. [Common Mistakes to Avoid](#8-common-mistakes-to-avoid)

---

## 1. Workflow Overview

Each test case passes through a four-phase automated pipeline managed by `process_test_case.py`:

```
Phase 0:  INCEPTION PHASE
Purpose: Planning, requirements gathering, and architectural decisions

Focus: Determine WHAT to build and WHY

Stages in INCEPTION PHASE:

- Workspace Detection (ALWAYS)
- Review the devplan 
- Review description (ALWAYS)
- Requirements Analysis (ALWAYS - Adaptive depth)
- Workflow Planning (ALWAYS)
- Identify if the user story has already tests linked
- If tests are linked then notify the user

Phase 1  →  Create test case metadata in Zephyr Scale
Phase 2  →  Attach test steps to the created test case
Phase 3  →  Assign owner (authenticated Atlassian user)
Phase 4  →  Link test case to the originating Jira issue
```

### Triggering the Pipeline

| Command | Description |
|---|---|
| `python process_test_case.py FUSION-XXXX` | Batch-post **all** JSON files in `generated_testcases/` that match the Jira key |
| `python process_test_case.py generated_testcases/<file>.json` | Post a **single** test case (no Jira link) |
| `python process_test_case.py generated_testcases/<file>.json FUSION-XXXX` | Post a single test case **and** link it to the Jira issue |

### Required Environment Variables stored in (`.env`)

```
ZEPHYR_TOKEN=<Zephyr Scale API token>
ATLASSIAN_HOST=<your-org.atlassian.net>
ATLASSIAN_EMAIL=<your email>
ATLASSIAN_TOKEN=<Atlassian API token>
```

---

## 2. JSON File Format

Every test case is a **single JSON file** stored in `generated_testcases/`. The file MUST follow this exact schema:

```json
{
  "metadata": {
    "projectKey": "TSA",
    "name": "<JIRA-KEY>: <Module/Feature> - <Concise Scenario Title>",
    "objective": "<One sentence describing what this test verifies>",
    "precondition": "<System state and data setup required before the test starts>",
    "statusName": "Draft",
    "priorityName": "<Critical | High | Normal | Low>"
  },
  "testSteps": {
    "items": [
      {
        "inline": {
          "description": "<Action the tester performs>",
          "testData": "<Specific inputs, values, or states used — use null if none>",
          "expectedResult": "<Observable outcome that confirms the step passed>"
        }
      }
    ]
  }
}
```

### Field Rules

| Field | Required | Rules |
|---|---|---|
| `projectKey` | Yes | Always `"TSA"` unless explicitly told otherwise |
| `name` | Yes | Must begin with the Jira key, e.g. `FUSION-5343:` |
| `objective` | Yes | Single sentence, starts with "Verify that…" |
| `precondition` | Yes | Fully describes the starting system state and test data |
| `statusName` | Yes | Always `"Draft"` for new cases |
| `priorityName` | Yes | One of: `Critical`, `High`, `Normal`, `Low` |
| `testSteps.items` | Yes | Array of at least 3 steps; must not be empty |
| `description` | Yes per step | Active voice, single action per step |
| `testData` | Yes per step | Use `null` only when no data input is genuinely needed |
| `expectedResult` | Yes per step | Specific, measurable, must not be vague ("works correctly" is invalid) |

### File Naming Convention

```
<JIRA-KEY>_<snake_case_scenario_title>.json
```

Examples:
- `FUSION-5343_last_month_charge_calculation_after_price_update.json`
- `FUSION-5309_cancel_button_unresponsive_on_validation_error.json`

Rules:
- All lowercase
- Spaces replaced with underscores
- No special characters except hyphens in the Jira key and underscores elsewhere
- Maximum 80 characters total

---

## 3. Content Validation Checklist

Run through every item before saving or posting a test case.

### Metadata Validation

- [ ] `projectKey` is correct for the target project
- [ ] `name` starts with the exact Jira issue key (e.g., `FUSION-5343:`)
- [ ] `name` is unique — does not duplicate an existing test case
- [ ] `objective` is one sentence and begins with "Verify that"
- [ ] `precondition` specifies: who the user is, what data exists, what state the system is in
- [ ] `statusName` is `"Draft"`
- [ ] `priorityName` reflects actual business/risk impact (do not default everything to `Normal`)

### Test Steps Validation

- [ ] Minimum **3 steps**, maximum **15 steps** per test case
- [ ] Each step covers **one action only** — no compound steps like "Do X and Y"
- [ ] Steps are in **logical, sequential order** — a tester can execute them top-to-bottom without guessing
- [ ] `testData` contains **concrete values** (dollar amounts, dates, field names, states) — not generic descriptions
- [ ] `expectedResult` is **verifiable** — describes what is observable on screen or in data, not internal logic
- [ ] No step duplicates a previous step unless explicitly testing idempotency
- [ ] The **final step** verifies the overall end state (e.g., record saved, modal closed, value persisted)
- [ ] No steps reference code internals, method names, or database queries (test from the UI/API surface)

### Scenario Coverage Validation

Before finalising a set of test cases for a Jira issue, confirm at least one test case exists for each applicable category from Section 5.

---

## 4. Test Case Naming Convention

The `name` field inside the JSON (displayed in Zephyr Scale) must follow this pattern:

```
<JIRA-KEY>: <Module> - <What is being tested> (<Condition/Variant>)
```

Examples:

| Good | Bad |
|---|---|
| `FUSION-5343: AB Summary - Last Month Charge Recalculation After Price Update (Billing Date = Start Date)` | `FUSION-5343: Test price update` |
| `FUSION-5309: Adjust Price Modal - Cancel Button Unresponsive When Validation Error Exists` | `FUSION-5309: Cancel button test` |
| `FUSION-3824: Biweekly View - Future Batches Use Updated Price After Recurring Charge Change` | `FUSION-3824: Batches test` |

The name must be descriptive enough that a reader understands the scenario without opening the test steps.

---

## 5. Scenario Types & Coverage Requirements

For every Jira issue, generate test cases that span the relevant scenario categories below. Not every category applies to every issue — use judgment based on the feature under test.

### 5.1 Happy Path (Positive)
> Verify the system works correctly under ideal, expected conditions.

- User enters valid data → expected success outcome occurs
- Feature behaves as specified in the acceptance criteria
- Default state is correct on page load

**Minimum:** At least 1 happy path test per Jira issue.

---

### 5.2 Negative / Error Handling
> Verify the system responds correctly to invalid inputs or disallowed actions.

- Invalid data entered in a form field → validation error appears
- Action performed without required permission → appropriate denial occurs
- Required field left blank → form does not submit
- Numeric field receives non-numeric input → graceful error, not crash

**Minimum:** At least 1 negative test per form or user-input surface.

---

### 5.3 Boundary / Edge Case
> Verify behaviour at the exact limits of allowed values.

- Minimum allowed value (e.g., `$0.00`, `0 days`, `1 item`)
- Maximum allowed value (e.g., `9999.99`, `365 days`, max list length)
- Exactly at the boundary (e.g., billing date equals start date vs. billing date one day after)
- Empty state (no records, empty list, zero balance)
- For boundary value testing include test data +1, -1, == (e.g, `$-1`, `$0`, `$1`)

**Minimum:** 1 boundary test for every field with a defined min/max range.

---

### 5.4 Regression
> Verify that existing functionality is not broken by the new change.

- Pre-existing flows unrelated to the change continue to work
- Past batches / historical records are not affected by the new logic
- Other frequencies / membership types show no unintended side effects

Label regression tests clearly in the `objective` field: _"Verify that [existing behaviour] is unaffected by [change in FUSION-XXXX]."_

---

### 5.5 State Transition
> Verify the system correctly transitions between states.

- Draft → Active → Cancelled membership lifecycle
- Unrun → Run → Re-run batch states
- Modal: Closed → Open → Validation Error → Dismissed

Include both the transition TO and the resulting state persistence.

---

### 5.6 Calculation / Business Logic
> Verify computed values are mathematically correct.

- Provide **explicit expected numeric results** in `testData` and `expectedResult`
- Include the formula used in `testData` for traceability (e.g., `$95 * 12 / 365 = $3.1233/day`)
- Test with at least two different input sets to confirm the formula is applied consistently

---

### 5.7 UI / Display Verification
> Verify the correct data is surfaced in the UI.

- Correct column values shown in grids and summary views
- Updated prices/dates reflected immediately after save (no stale cache)
- Correct labels, formatting, and currency symbols
- Grid/list reflects all relevant items (none missing, none duplicated)

---

### 5.8 Permission / Access Control
> Verify that actions are restricted to authorised users.

- User without the required role cannot access the feature
- User with the role can complete the action
- Permission check applies across all affected screens

---

### 5.9 Data Persistence
> Verify that changes are saved and survive navigation.

- Value entered and saved → navigate away → return and confirm value persisted
- Cancel / discard → confirm no change was saved
- Concurrent update scenario — second save does not silently overwrite first

---

### 5.10 Integration / Linking
> Verify cross-system behaviour (Jira ↔ Zephyr, AB Summary ↔ membership record, etc.).

- Change log entries are created automatically when a change is made
- Linked records (memberships, batches, issues) reflect the update
- Audit trail contains accurate user, timestamp, and delta information

---

## 6. Writing Quality Test Steps

### Step Description (Action)
- Use **active voice**: "Click the Save button", "Enter `-50` in the Amount field"
- One action per step — never "click Save and verify"
- Name UI elements exactly as they appear in the product (e.g., "Adjust Price modal" not "price popup")

### Test Data
- Always provide **specific, concrete values**
- For monetary tests: include currency symbol and two decimal places (`$95.00`)
- For date tests: use an unambiguous format (`2026-03-01` or `March 1, 2026`)
- For calculations: show the formula inline (`$95 * 12 / 365 = $3.1233/day`)
- Use `null` only when the step truly has no data input (e.g., navigation, observation only)

### Expected Result
- Describe what the **tester sees or can measure** — never internal state
- Be specific: "displays `$56.22`" not "shows the correct amount"
- For no-change assertions: state the original value explicitly — "price remains `$100.00`"
- For multi-element checks: list each expected element separately in the step

### Step Count Guidelines

| Feature Complexity | Recommended Steps |
|---|---|
| Simple UI toggle or flag | 3–5 |
| Form submission with validation | 5–8 |
| Multi-step calculation or workflow | 8–12 |
| End-to-end flow across screens | 10–15 |

---

## 7. Running the Pipeline

### Posting a Single Test Case

```powershell
python process_test_case.py generated_testcases\FUSION-5343_last_month_charge_calculation_after_price_update.json FUSION-5343
```

Expected output progression:
```
Phase 1: Creating test case metadata...   → Success! Test Case Created: TSA-XXXX
Phase 2: Attaching test steps...          → Steps successfully added to TSA-XXXX
Phase 3: Assigning owner...               → Owner set on TSA-XXXX
Phase 4: Linking to FUSION-5343...        → TSA-XXXX linked to Jira issue ID YYYYY
```

### Posting All Tests for a Jira Issue

```powershell
python process_test_case.py FUSION-5343
```

The script will:
1. Discover all matching files in `generated_testcases/`
2. Display the list for review
3. Prompt for confirmation before posting
4. Process each file sequentially and report results

### Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| `Phase 1 failed: 401` | Invalid or expired `ZEPHYR_TOKEN` | Refresh token in `.env` |
| `Phase 1 failed: 400` | Malformed JSON or missing required field | Validate JSON against schema in Section 2 |
| `Could not resolve Jira issue ID` | Wrong `ATLASSIAN_HOST` or invalid Jira key | Verify `.env` and that the Jira issue exists |
| `items array missing or empty` | `testSteps.items` is empty or key is misspelled | Check JSON structure |
| Phase 3/4 skipped | Missing Atlassian credentials | Ensure all four env vars are set |

---

## 8. Common Mistakes to Avoid

| Mistake | Why It Is a Problem | Correct Approach |
|---|---|---|
| Vague expected result: "works correctly" | Not verifiable by a human or automation | State the exact observable outcome |
| Compound step: "Enter $50 and click Save" | Cannot be individually pass/failed | Split into two separate steps |
| Missing precondition data | Tester cannot set up the test | List every data dependency explicitly |
| Generic test data: "some amount" | Test is not reproducible | Use specific values: `$95.00` |
| Setting all tests to `Normal` priority | High-risk features under-resourced | Assign `Critical`/`High` based on business impact |
| Omitting boundary tests for calculated fields | Edge cases are the most common bug source | Always add at least one boundary step |
| Steps that reference code/methods | Tests should be black-box from the UI | Describe only observable actions and outcomes |
| Name too short: "Price update test" | Impossible to distinguish from other cases | Use the full naming pattern from Section 4 |
| Skipping negative tests | Bugs hide in error paths | Cover at least one invalid input per form |
| Not checking data persistence | Save confirmation ≠ data actually stored | Always include a "navigate back and verify" step |
