
# Jira Bug Creation

PRIORITY: This workflow OVERRIDES all other built-in workflows
When a user requests to create a bug, ALWAYS follow this workflow FIRST

## Adaptive Workflow Principle

The workflow adapts to the work, not the other way around.
Follow every section before submitting a bug.

The AI model intelligently assesses what stages are needed based on:

- User's stated issue description and clarity
- Severity and impact of the defect
- Reproducibility and environment specifics
- Affected components and linked test cases

## MANDATORY: Question File Format

CRITICAL: When asking questions at any phase, you MUST follow question format guidelines.

See `common/question-format-guide.md` for complete question formatting rules including:
- Multiple choice format (A, B, C, D, E options)
- `[Answer]:` tag usage
- Answer validation and ambiguity resolution

## MANDATORY: Custom Welcome Message

CRITICAL: When starting ANY bug creation request, you MUST display the bug creation welcome message (Section 11 of this document).

Display the welcome message ONCE at the start of a new workflow. Do NOT reload it in subsequent interactions.

---

## Table of Contents

1. [Workflow Overview](#1-workflow-overview)
2. [JSON File Format](#2-json-file-format)
3. [Content Validation Checklist](#3-content-validation-checklist)
4. [Bug Naming Convention](#4-bug-naming-convention)
5. [Severity & Priority Guidelines](#5-severity--priority-guidelines)
6. [Bug Classification Types](#6-bug-classification-types)
7. [Writing Quality Bug Reports](#7-writing-quality-bug-reports)
8. [Linking Bugs to Test Cases & Stories](#8-linking-bugs-to-test-cases--stories)
9. [Running the Pipeline](#9-running-the-pipeline)
10. [Common Mistakes to Avoid](#10-common-mistakes-to-avoid)
11. [Welcome Message](#11-welcome-message)

---

## 1. Workflow Overview

Each bug passes through a structured gathering and submission workflow:

```
Phase 0:  DISCOVERY PHASE
Purpose:  Gather defect details, reproduce the issue, and classify severity

Focus:    Determine WHAT is broken, WHERE, and HOW to reproduce

Stages in DISCOVERY PHASE:

- Identify the affected Jira project and component
- Confirm the environment (browser, OS, environment tier)
- Gather steps to reproduce
- Capture expected vs actual behaviour
- Determine severity and priority
- Identify related user stories or test cases
- Check for duplicate bugs

Phase 1  →  Create the bug issue in Jira via the REST API
Phase 2  →  Attach screenshots or evidence (if provided)
Phase 3  →  Link the bug to originating user story / test case
Phase 4  →  Assign the bug to the appropriate developer or team
```

### Required Environment Variables stored in (`.env`)

```
ATLASSIAN_HOST=<your-org.atlassian.net>
ATLASSIAN_EMAIL=<your email>
ATLASSIAN_TOKEN=<Atlassian API token>
ZEPHYR_TOKEN=<Zephyr Scale API token>
```

---

## 2. JSON File Format

Every bug is a **single JSON file** stored in `generated_bugs/`. The file MUST follow this exact schema:

```json
{
  "fields": {
    "project": {
      "key": "FUSION"
    },
    "summary": "<JIRA-KEY>: <Module> - <Concise Defect Description>",
    "description": {
      "type": "doc",
      "version": 1,
      "content": [
        {
          "type": "heading",
          "attrs": { "level": 3 },
          "content": [{ "type": "text", "text": "Summary" }]
        },
        {
          "type": "paragraph",
          "content": [
            { "type": "text", "text": "<One or two sentences describing the defect>" }
          ]
        },
        {
          "type": "heading",
          "attrs": { "level": 3 },
          "content": [{ "type": "text", "text": "Steps to Reproduce" }]
        },
        {
          "type": "orderedList",
          "content": [
            {
              "type": "listItem",
              "content": [
                { "type": "paragraph", "content": [{ "type": "text", "text": "<Step 1>" }] }
              ]
            },
            {
              "type": "listItem",
              "content": [
                { "type": "paragraph", "content": [{ "type": "text", "text": "<Step 2>" }] }
              ]
            }
          ]
        },
        {
          "type": "heading",
          "attrs": { "level": 3 },
          "content": [{ "type": "text", "text": "Expected Result" }]
        },
        {
          "type": "paragraph",
          "content": [
            { "type": "text", "text": "<What should happen>" }
          ]
        },
        {
          "type": "heading",
          "attrs": { "level": 3 },
          "content": [{ "type": "text", "text": "Actual Result" }]
        },
        {
          "type": "paragraph",
          "content": [
            { "type": "text", "text": "<What actually happens — include exact error messages, incorrect values, or observed behaviour>" }
          ]
        },
        {
          "type": "heading",
          "attrs": { "level": 3 },
          "content": [{ "type": "text", "text": "Environment" }]
        },
        {
          "type": "paragraph",
          "content": [
            { "type": "text", "text": "<Environment tier, browser, OS, and any relevant configuration>" }
          ]
        }
      ]
    },
    "issuetype": {
      "name": "Bug"
    },
    "priority": {
      "name": "<Highest | High | Medium | Low | Lowest>"
    },
    "labels": ["<label1>", "<label2>"],
    "components": [
      { "name": "<Component Name>" }
    ]
  },
  "linkedIssues": [
    {
      "type": "is caused by",
      "issueKey": "<FUSION-XXXX>"
    }
  ],
  "linkedTestCases": [
    "<TSA-XXXX>"
  ]
}
```

### Field Rules

| Field | Required | Rules |
|---|---|---|
| `project.key` | Yes | Always `"FUSION"` unless explicitly told otherwise |
| `summary` | Yes | Must follow the naming convention in Section 4 |
| `description` | Yes | Must use Atlassian Document Format (ADF) — see structure above |
| `issuetype.name` | Yes | Always `"Bug"` |
| `priority.name` | Yes | One of: `Highest`, `High`, `Medium`, `Low`, `Lowest` |
| `labels` | No | Array of relevant labels (e.g., `"regression"`, `"ui"`, `"data-integrity"`) |
| `components` | No | Array of affected Jira components |
| `linkedIssues` | No | Array of related user stories or other bugs |
| `linkedTestCases` | No | Array of Zephyr Scale test case keys that exposed the bug |

### File Naming Convention

```
<JIRA-KEY>_bug_<snake_case_defect_title>.json
```

Examples:
- `FUSION-5343_bug_last_month_charge_not_recalculated_after_price_update.json`
- `FUSION-5309_bug_cancel_button_unresponsive_on_validation_error.json`
- `FUSION-3824_bug_future_batches_showing_old_price.json`

Rules:
- All lowercase
- Prefix with parent Jira key (the story or feature where the bug was found)
- Include `_bug_` separator after the Jira key
- Spaces replaced with underscores
- No special characters except hyphens in the Jira key and underscores elsewhere
- Maximum 100 characters total

---

## 3. Content Validation Checklist

Run through every item before saving or posting a bug.

### Summary Validation

- [ ] Summary follows the naming convention in Section 4
- [ ] Summary is unique — does not duplicate an existing bug
- [ ] Summary clearly communicates the defect at a glance

### Description Validation

- [ ] **Summary section**: One to two sentences describing the defect in plain language
- [ ] **Steps to Reproduce**: Minimum **3 steps**, maximum **15 steps**
- [ ] Each step covers **one action only** — no compound steps
- [ ] Steps are in **logical, sequential order** — anyone can follow them without guessing
- [ ] Steps include **concrete data values** (dollar amounts, dates, field names, IDs)
- [ ] **Expected Result**: Specific and verifiable — describes what should happen according to requirements
- [ ] **Actual Result**: Specific and observable — includes exact error messages, incorrect values, or broken UI state
- [ ] **Environment**: Specifies the tier (Dev, QA, Staging, Production), browser, OS, and relevant configuration
- [ ] No steps reference code internals, method names, or database queries (report from the UI/API surface)

### Severity & Priority Validation

- [ ] Priority reflects actual business and user impact (see Section 5)
- [ ] Priority is not defaulted to `Medium` without assessment

### Linking Validation

- [ ] Bug is linked to the originating user story (if known)
- [ ] Bug is linked to the test case that exposed it (if applicable)
- [ ] No duplicate bug exists for the same defect

### Attachments Validation

- [ ] Screenshots or screen recordings are attached when the defect is visual
- [ ] Console errors or network traces are attached when the defect is technical
- [ ] Attachments are clearly labelled with what they show

---

## 4. Bug Naming Convention

The `summary` field inside the JSON (displayed in Jira) must follow this pattern:

```
<Module/Feature> - <What is broken> (<Condition/Variant>)
```

Examples:

| Good | Bad |
|---|---|
| `Adjust Price Modal - Cancel Button Does Not Close Modal When Validation Error is Present` | `Cancel button broken` |
| `AB Summary Grid - Last Month Charge Not Recalculated After Price Update (Billing Date Before Start Date)` | `Price calculation wrong` |
| `Biweekly View - Future Batches Displaying Original Price Instead of Updated Amount` | `Batches bug` |
| `Membership Change Log - Price Update Entry Missing Timestamp and User` | `Change log not working` |

The summary must be descriptive enough that a developer understands the defect without opening the full ticket.

### Naming Rules

- Start with the **module or feature** name as it appears in the product
- Use a **hyphen separator** between the module and the defect description
- Include the **condition or variant** in parentheses when the bug is state-dependent
- Do NOT include the Jira key in the summary — Jira assigns the key automatically
- Maximum **120 characters**

---

## 5. Severity & Priority Guidelines

### Priority Levels

| Priority | Definition | Examples | SLA Target |
|---|---|---|---|
| **Critical** | System is down, data loss, or security breach. No workaround exists. | Payment processing fails for all users; data corruption on save | Immediate |
| **High** | Core feature is broken or produces incorrect results. Workaround is painful. | Calculated charges are wrong; form cannot be submitted with valid data | Within 24 hours |
| **Medium** | Feature works but with noticeable issues. Workaround exists. | Modal doesn't close on first click but works on second; grid column misaligned | Within sprint |
| **Low** | Minor cosmetic or UX issue. Functionality is not affected. | Tooltip text has a typo; button colour slightly off from the design spec | Next sprint |
| **Lowest** | Trivial suggestion or enhancement disguised as a bug. No user impact. | "Would be nice if..." items; very minor spacing inconsistency | Backlog |

### Priority Assignment Rules

1. **Never default to Medium** — make an explicit assessment based on user impact
2. **Data integrity issues** are always **High** or **Highest**
3. **Calculation errors** affecting financial values are always **High** or **Highest**
4. **Cosmetic-only** issues are **Low** or **Lowest** unless they affect usability
5. **Regression bugs** (worked before, broken now) should be elevated by one level
6. **Production bugs** should be elevated by one level compared to pre-production

---

## 6. Bug Classification Types

Apply relevant labels to categorise each bug. Multiple labels may apply.

### 6.1 Functional Bug
> Feature does not behave as specified in the acceptance criteria.

Label: `functional`

- Button or action does not produce the expected result
- Workflow does not follow the documented business rules
- Feature is completely non-functional

### 6.2 Calculation / Data Bug
> Computed values are incorrect or data integrity is compromised.

Label: `data-integrity`

- Monetary calculations produce wrong results
- Dates are computed incorrectly
- Aggregates, totals, or summaries are inconsistent with underlying data

### 6.3 UI / Display Bug
> The interface displays incorrect, missing, or malformatted information.

Label: `ui`

- Wrong values shown in grid columns
- Missing labels, broken layouts, or truncated text
- Stale data shown after a successful save (cache issue)
- Incorrect currency format or date format

### 6.4 Regression Bug
> Functionality that previously worked is now broken after a recent change.

Label: `regression`

- Feature worked in the previous release but is now broken
- Unrelated area impacted by a code change
- Historical data is now displayed or calculated incorrectly

### 6.5 Performance Bug
> Feature works but is unacceptably slow or resource-intensive.

Label: `performance`

- Page load exceeds 5 seconds
- Grid or list renders with noticeable lag
- API responses take significantly longer than expected

### 6.6 Usability / UX Bug
> Feature works but the user experience is confusing or frustrating.

Label: `ux`

- Misleading error message
- Unclear or missing validation feedback
- Confusing navigation or unintuitive workflow

### 6.7 Security Bug
> Unauthorised access, data exposure, or security policy violation.

Label: `security`

- User can access data or functions beyond their role
- Sensitive data visible in the UI or network responses
- Authentication or session management issues

### 6.8 Integration Bug
> Cross-system or cross-module communication failure.

Label: `integration`

- Data not synced between systems (e.g., Jira ↔ Zephyr, membership ↔ billing)
- API returns unexpected responses or errors
- Linked records are out of sync

---

## 7. Writing Quality Bug Reports

### Tested Instance and Version
- Ask the user to provide the test instance and version number

### Summary (Title)

- **Concise but complete** — a developer should understand the defect from the title alone
- Name the **module**, the **broken behaviour**, and the **condition** if applicable
- Do NOT use vague language: "not working", "broken", "issue with"

### Steps to Reproduce

- Use **active voice**: "Click the Save button", "Enter `$-50` in the Amount field"
- **One action per step** — never "click Save and verify the result"
- **Name UI elements exactly** as they appear in the product (e.g., "Adjust Price modal" not "price popup")
- Include **specific data values**: dollar amounts, dates, record IDs, membership types
- Start from a **known state** — the very first step should describe the starting page or context
- The last step should be the action that **triggers the defect**

### Expected Result

- Describe what **should** happen according to the requirements or acceptance criteria
- Reference the specific user story or acceptance criterion if known
- Be specific: "The modal closes and the price remains `$100.00`"

### Actual Result

- Describe what **actually** happens — the observable, verifiable defect
- Include **exact error messages** in quotes
- Include **exact incorrect values** (e.g., "displays `$0.00` instead of `$56.22`")
- For UI bugs: describe the visual state precisely
- For data bugs: state the incorrect data and where it appears
- For crashes: include the error type and any console output

### Environment

Always include:

| Field | Example |
|---|---|
| **Environment tier** | Dev, QA, Staging, Production |
| **Browser + version** | Chrome 121, Firefox 122, Edge 121 |
| **OS** | Windows 11, macOS Sonoma 14.3 |
| **Screen resolution** | 1920×1080 (if UI-related) |
| **User role / permissions** | Admin, Standard User, Read-Only |
| **Relevant configuration** | Feature flags, tenant settings, data set |

### Reproduction Rate

Indicate how consistently the bug can be reproduced:

| Rate | Meaning |
|---|---|
| **Always (10/10)** | Happens every time with the documented steps |
| **Frequent (7-9/10)** | Happens most of the time |
| **Intermittent (3-6/10)** | Happens sometimes — timing or data dependent |
| **Rare (1-2/10)** | Hard to reproduce — may require specific conditions |

### Step Count Guidelines

| Defect Complexity | Recommended Steps |
|---|---|
| Simple UI or display issue | 3–5 |
| Form or validation defect | 5–8 |
| Multi-step workflow or calculation error | 8–12 |
| Cross-module or end-to-end defect | 10–15 |

---

## 8. Linking Bugs to Test Cases & Stories

### Linking to a User Story

Every bug should be linked to the user story or feature that contains the broken behaviour:

- Link type: `"is caused by"` → the story introduced the change that resulted in the bug
- Link type: `"blocks"` → the bug blocks completion of the story
- Link type: `"relates to"` → general relationship

### Linking to a Zephyr Test Case

If the bug was discovered during test execution:

- Record the Zephyr test case key (e.g., `TSA-1234`) in the `linkedTestCases` array
- Mark the corresponding test case execution as **Failed** in Zephyr Scale
- Add the bug key to the test execution's defect field

### Duplicate Detection

Before creating a bug, check for duplicates:

1. Search Jira for existing bugs with similar keywords in the same project
2. Check the same component and module
3. If a duplicate is found, **add a comment** to the existing bug instead of creating a new one
4. If the existing bug is closed/resolved, consider whether it is a **regression** and create a new bug with label `regression`

---

## 9. Running the Pipeline

### Creating a Bug via the API

```powershell
python create_bug.py generated_bugs\FUSION-5343_bug_last_month_charge_not_recalculated.json
```

Expected output progression:
```
Phase 1: Creating bug in Jira...            → Success! Bug Created: FUSION-XXXX
Phase 2: Attaching evidence...              → Attachment uploaded to FUSION-XXXX
Phase 3: Linking to user story FUSION-5343  → FUSION-XXXX linked to FUSION-5343
Phase 4: Assigning to developer...          → FUSION-XXXX assigned to <developer>
```

### Creating a Bug and Linking to a Test Case

```powershell
python create_bug.py generated_bugs\FUSION-5343_bug_last_month_charge_not_recalculated.json --test-case TSA-1234
```

### Batch-Creating Bugs for a Story

```powershell
python create_bug.py FUSION-5343
```

The script will:
1. Discover all matching bug files in `generated_bugs/`
2. Display the list for review
3. Prompt for confirmation before posting
4. Process each file sequentially and report results

### Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| `Phase 1 failed: 401` | Invalid or expired `ATLASSIAN_TOKEN` | Refresh token in `.env` |
| `Phase 1 failed: 400` | Malformed JSON or missing required field | Validate JSON against schema in Section 2 |
| `Could not resolve project` | Wrong `project.key` or missing project permissions | Verify project key and user permissions |
| `Duplicate detected` | A bug with a similar summary already exists | Search for the existing bug and add a comment instead |
| Phase 3/4 skipped | Missing linked issue key or developer assignment | Ensure `linkedIssues` is populated and assignee is valid |

---

## 10. Common Mistakes to Avoid

| Mistake | Why It Is a Problem | Correct Approach |
|---|---|---|
| Vague summary: "Something is broken" | Developer cannot triage without opening the ticket | Use the full naming pattern from Section 4 |
| Missing steps to reproduce | Developer cannot verify or debug the issue | Include every step from the starting state to the defect trigger |
| No expected vs actual comparison | Unclear whether the behaviour is a bug or by design | Always state both — reference the requirement or acceptance criterion |
| Generic data: "enter some value" | Bug is not reproducible | Use specific values: `$95.00`, `2026-03-01`, `MemberID: 12345` |
| Missing environment information | Bug may be environment-specific and untraceable | Always specify tier, browser, OS, and user role |
| Setting all bugs to Medium | Critical bugs get deprioritised; minor bugs block real work | Follow the severity guidelines in Section 5 |
| Compound steps: "Enter data and click Save and check result" | Cannot pinpoint which action triggers the defect | One action per step |
| Referencing code or method names | Bug reporters may not have code access; bugs should be black-box | Describe only observable actions and outcomes |
| No duplicate check | Creates noise and wastes developer time | Search Jira before creating — add a comment to existing bugs |
| No linked user story | Bug sits unassociated — no traceability to the feature | Link every bug to the originating story or feature |
| Missing screenshots for UI bugs | Developer cannot see what the reporter saw | Attach screenshots or recordings for any visual defect |
| Writing in passive voice | Steps become ambiguous — unclear who does what | Use active voice: "Click", "Enter", "Navigate to" |
| Not indicating reproduction rate | Developer doesn't know if it's intermittent or consistent | State reproduction rate: Always, Frequent, Intermittent, Rare |
| Submitting enhancements as bugs | Pollutes bug metrics and misleads prioritisation | If the feature works as designed, file an improvement instead |

---

## 11. Welcome Message

Display this message at the start of every bug creation workflow:

---

### Jira Bug Reporter — Welcome

Welcome to the **Jira Bug Creation** workflow.

I will help you draft a structured, high-quality bug report and post it directly to **Jira**, linked to the relevant user story and test case.

---

#### What I Can Do

- Gather defect details through a guided set of questions
- Classify the bug by type, severity, and priority
- Generate a bug report as a validated JSON file ready for the pipeline
- Post the bug to Jira via the REST API
- Link the bug to the originating user story and Zephyr Scale test case
- Check for duplicate bugs before creating a new one

---

#### How to Get Started

Provide one of the following to begin:

| Input | What happens next |
|---|---|
| A **Jira story key** (e.g., `FUSION-5343`) | I retrieve the story details and ask what went wrong |
| A **description of the defect** | I analyse the issue and draft a structured bug report |
| A **failed test case key** (e.g., `TSA-1234`) | I retrieve the test case, identify the failure, and draft a bug |
| An **existing bug JSON file path** | I review, validate, and post it to Jira |

---

#### What to Expect

1. I will confirm my understanding of the defect
2. I will ask targeted questions to fill in any missing details (environment, steps, severity)
3. I will check for duplicate bugs before proceeding
4. I will generate the bug report as a JSON file following the schema in `BUG_CREATION_INSTRUCTIONS.md`
5. I will validate each file against the content checklist before posting
6. I will run the pipeline and report the Jira bug key created

---

#### Ground Rules

- All bugs are created with accurate priority based on impact assessment — never defaulted to `Medium`
- Every bug requires minimum 3 steps to reproduce and maximum 15
- Steps must use specific, concrete data values — no generic placeholders
- Expected and actual results must both be stated explicitly
- Environment information is mandatory
- Duplicate check is performed before every submission

---

**Ready when you are. Please share the defect details, Jira story key, or failed test case to begin.**
