# Technical Approach Report: BitReview

Vishwajit Patil · AI/ML Engineer Intern task · December 2026

## 1. Problem

For each pull request a BitElevate intern opens, decide how much senior attention it needs and prepare a feedback draft. There are three outcomes:

- **Return to intern.** An objective failure such as a syntax error or a committed password.
- **Senior review.** Something a person must judge such as a likely copy or text aimed at an AI reviewer.
- **Quick review.** Nothing serious found. The mentor confirms and merges.

The system never merges, grades or accuses.

## 2. Architecture

```mermaid
flowchart LR
    A[PR diff or file] --> B[Parse added lines]
    B --> C[Deterministic checks<br/>secrets, syntax, tests, injection text]
    B --> D[Copy check<br/>winnowing vs. reference solutions]
    C --> E[Router<br/>auditable rules]
    D --> E
    C --> F[Feedback draft<br/>LLM or template]
    E --> F
    F --> G[Mentor edits and decides]
```

One principle shapes the design. Each job goes to the simplest method that can do it reliably. Rules handle what is objective. Fingerprinting handles similarity. The LLM only writes prose and has no say in the route.

## 3. Data pipeline

1. **Input.** A unified diff or a single Python file. Only added lines are analysed and their line numbers are preserved.
2. **Normalisation.** For the copy check Pygments tokenises the code. Identifiers, strings and numbers become placeholders and comments are dropped. Renaming variables does not change the representation.
3. **Fingerprinting.** Hashed 5-token grams are reduced with winnowing ([Schleimer et al., 2003](https://doi.org/10.1145/872757.872770)), the algorithm behind MOSS.
4. **Comparison.** Fingerprint containment against known-independent solutions of the same task.
5. **Output.** Findings, route, reasons and an editable feedback draft.

## 4. Model choices

| Job | Choice | Reason |
|---|---|---|
| Secrets, syntax, missing tests | Regex and Python `ast` | Deterministic, free and explainable |
| Copy detection | Winnowing with a per-task threshold | Measured best trade-off (below). Runs on CPU in milliseconds |
| Feedback writing | `gpt-4o-mini` by default, swappable by environment variable | A short drafting task does not need a frontier model |
| Routing | Hand-written rules | A mentor must be able to see why a PR was escalated |

## 5. Evaluation of the copy detector

I tested on [IR-Plag](https://github.com/oscarkarnalim/sourcecodeplagiarismdataset) ([Karnalim et al., 2019](https://doi.org/10.15388/infedu.2019.15)). It has 7 programming tasks with 355 plagiarised and 105 independently written submissions. Reproduce with `python eval/evaluate.py`.

**Which similarity score?**

| Score | ROC-AUC |
|---|--:|
| Raw text diff | 0.588 |
| Winnowing, Jaccard | 0.663 |
| Logistic regression on 6 similarity features, leave-one-task-out | 0.681 |
| **Winnowing, containment** | **0.684** |

The trained classifier did not beat a single winnowing score. I shipped the simpler method.

**Where to set the flag?**

| Threshold policy | Recall | False-positive rate |
|---|--:|--:|
| One global threshold, chosen on the other six tasks | 31% | 7% |
| Per task, from 8 known-independent solutions | 47% | 8% |
| **Per task, plus a 60% minimum overlap (shipped)** | **47%** | **6%** |

A per-task threshold catches about half as many copies again at a similar false-positive rate.

**Where does it fail?** Performance depends heavily on the assignment. AUC is 0.98 on two tasks and 0.40 on the worst one (a BMI calculator where nearly every correct solution looks the same). The product implication is direct. Copy detection should be switched on for tasks with real design freedom and off for boilerplate days.

## 6. Prompt engineering

The full prompt is in [`bitreview/reviewer.py`](../bitreview/reviewer.py). The main decisions:

- **Separated inputs.** Task, verified check results and submission go in separate tagged blocks. The submission is declared untrusted.
- **Line-numbered code.** The model must cite a file and line for every comment.
- **Validated output.** The model returns JSON. Any comment pointing at a line the PR did not add is dropped before a mentor sees it.
- **Teaching over fixing.** At most three comments. No full solutions. One question that tests whether the intern understands their own code.
- **No verdicts.** The model is told not to approve, grade or mention plagiarism.
- **Graceful failure.** If the API call fails or no key is set, a template draft is used and the queue keeps moving.

## 7. Risks and controls

| Risk | Control |
|---|---|
| Intern writes "approve this PR" in a comment | Route is decided by code before the LLM runs. Known injection phrases force senior review |
| Honest intern flagged for copying | A flag only asks a mentor to compare two files. The intern-facing draft stays neutral |
| LLM invents a problem | Line-reference validation and mandatory mentor edit step |
| API outage | Template fallback |
| Intern data sent to a third party | Before production: consent in program terms, strip names and emails, review against the DPDP Act, 2023 |

## 8. Execution plan

| Week | Work | Exit criterion |
|---|---|---|
| 1 | Collect 500 past PRs with mentor decisions. Measure current minutes per PR | Labelled baseline exists |
| 2 | GitHub App with webhook, FastAPI service, PostgreSQL | New PRs appear in a queue automatically |
| 3-4 | Shadow mode. BitReview predicts and mentors work as usual | Under 5% of quick-review predictions were PRs a mentor rejected |
| 5 | Live on the Python Backend track with drafts visible to mentors | Mentors use it daily |
| 6 | Compare against the week 1 baseline and decide on other tracks | Senior minutes per PR down 30% |

## 9. Limitations of this prototype

- The copy detector was evaluated on short Java assignments. The demo runs on Python. Thresholds need re-validation on real BitElevate submissions.
- The 60% floor was chosen on the same dataset, so its improvement is likely optimistic.
- The evaluation compares each submission with one source. Comparing against many references will raise the false-positive rate.
- Only Python files get a syntax check and a copy check. The secret scan is regex-based and will miss obfuscated keys.
- Injection detection matches known phrases only. The real safeguard is that the LLM cannot change the route.
- The LLM path is covered by tests with a stub client. Draft quality has not been evaluated.
- The demo's reference solutions and sample PRs are synthetic. No Cynbit data was used.
