# Question Format Guide

This guide defines the standard format for all questions asked during the test case generation workflow. Every question posed to the user MUST follow these rules.

---

## 1. Multiple Choice Format

Use multiple choice when the answer must come from a finite, known set of options.

### Structure

```
<Question text ending with a question mark>

A. <Option 1>
B. <Option 2>
C. <Option 3>
D. <Option 4>
E. <Option 5>

[Answer]:
```

### Rules

- Label options with capital letters: `A.`, `B.`, `C.`, `D.`, `E.`
- Maximum **5 options** per question
- Minimum **2 options** per question
- Each option must be **mutually exclusive** — options must not overlap in meaning
- One option may be `"Other — please describe"` when the list may not be exhaustive
- Never include an option that is clearly the correct answer in a quiz or self-assessment context (this would reveal the answer)
- Keep option text concise — one line per option
- Do **not** pre-select or mark any option as recommended in quiz contexts

### Example

```
Which scenario type best describes this test case?

A. Happy Path — valid inputs producing a success outcome
B. Negative / Error Handling — invalid inputs or disallowed actions
C. Boundary / Edge Case — values at the exact limits of a defined range
D. Regression — verifying existing behaviour is unaffected by the change
E. Calculation / Business Logic — verifying a computed numeric result

[Answer]:
```

---

## 2. Yes / No Format

Use for binary decisions where no nuance is required.

```
<Question text ending with a question mark>

A. Yes
B. No

[Answer]:
```

---

## 3. Free-Text Format

Use when the answer cannot be predicted from a fixed list (e.g., a specific dollar amount, a date, a Jira key).

```
<Question text ending with a question mark>

[Answer]:
```

Do **not** add lettered options when asking for free-text input. The `[Answer]:` tag alone signals an open-ended response.

---

## 4. [Answer]: Tag Usage

- The `[Answer]:` tag MUST appear at the end of every question block, on its own line
- Leave a blank line between the last option and `[Answer]:`
- When the user responds, they may either:
  - Type the letter (`A`, `B`, etc.) for multiple choice
  - Type free-form text for open-ended questions
- After the user responds, the AI must echo back the selected option in full before proceeding (e.g., _"Understood — you selected B: Negative / Error Handling."_)

---

## 5. Batching Questions

When multiple questions are required at the same phase, group them together rather than asking one at a time.

### Batching Rules

- Ask no more than **4 questions per batch**
- Number each question when batching: `Question 1 of 3:`, `Question 2 of 3:`, etc.
- Each question in a batch must still include its own `[Answer]:` tag
- Separate questions with a horizontal rule (`---`) for readability

### Batched Example

```
Question 1 of 2: What is the priority for this test case?

A. Critical — core financial transaction, data loss risk
B. High — significant user-facing feature
C. Normal — standard feature with limited risk
D. Low — cosmetic or informational only

[Answer]:

---

Question 2 of 2: Does this test case require a specific membership record to be set up in advance?

A. Yes — I will specify the required data
B. No — the test can use any existing active membership

[Answer]:
```

---

## 6. Answer Validation

After the user provides an answer, the AI must:

1. **Confirm the selection** — restate the chosen option in plain English
2. **Flag ambiguity** — if the answer is unclear (e.g., partial letter, multiple letters), ask for clarification before proceeding
3. **Reject out-of-range responses** — if a letter is given that does not correspond to an option, re-display the question
4. **Never guess** — do not infer an answer from context if the response is genuinely ambiguous

### Ambiguity Resolution Example

> User responds: "maybe B or C"

Correct AI response:
```
Your answer references two options. Please select one:

B. Negative / Error Handling — invalid inputs or disallowed actions
C. Boundary / Edge Case — values at the exact limits of a defined range

[Answer]:
```

---

## 7. When NOT to Use Multiple Choice

Do not use multiple choice when:

- The set of valid answers is too large or unpredictable (use free-text instead)
- The question requires a numeric value, date, or Jira key
- Options would be misleading or artificially constrain a valid answer
- The question is purely confirmatory ("Does this look right?" → use Yes/No format)
