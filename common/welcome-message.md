# Zephyr Test Case Generator — Welcome

Welcome to the **Zephyr Test Case Generation** workflow.

I will help you generate structured, high-quality test cases and post them directly to **Zephyr Scale**, linked to your Jira issue.

---

## What I Can Do

- Analyse a Jira issue (acceptance criteria, description, dev notes) and propose test cases
- Generate test cases covering: Happy Path, Negative, Boundary, Regression, State Transition, Calculation, UI, Permissions, Persistence, and Integration scenarios
- Write each test case as a validated JSON file ready for the pipeline
- Post test cases to Zephyr Scale via `process_test_case.py`
- Link each test case back to the originating Jira issue automatically

---

## How to Get Started

Provide one of the following to begin:

| Input | What happens next |
|---|---|
| A **Jira issue key** (e.g., `FUSION-5343`) | I retrieve the issue details and propose a test case plan |
| A **feature description or acceptance criteria** | I analyse the requirements and draft test scenarios |
| An **existing JSON file path** | I review, validate, and post it to Zephyr Scale |

---

## What to Expect

1. I will confirm my understanding of the feature under test
2. I will propose a set of scenario types and ask for your approval before writing test cases
3. I will generate each test case as a JSON file following the schema in `INSTRUCTIONS.md`
4. I will validate each file against the content checklist before posting
5. I will run the pipeline and report the Zephyr Scale test case IDs created

---

## Useful Commands

```powershell
# Post all test cases for a Jira issue
python process_test_case.py FUSION-XXXX

# Post a single test case and link it
python process_test_case.py generated_testcases\<file>.json FUSION-XXXX

# Post a single test case without linking
python process_test_case.py generated_testcases\<file>.json
```

---

## Ground Rules

- All test cases are created as `"Draft"` status — you review before promoting
- Priority is assigned based on business risk, not defaulted to `Normal`
- Every test case requires a minimum of 3 steps and a maximum of 15
- Test data must be specific and concrete — no generic placeholders
- Expected results must be verifiable and observable, not vague

---

**Ready when you are. Please share the Jira issue key or feature description to begin.**
