# BitReview

First-pass pull request triage for [Cynbit BitElevate](https://cynbit.in/bitelevate). Built for the Cynbit AI/ML Engineer Intern task.

BitElevate interns open a pull request every day for 60 days and senior evaluators review each one. BitReview sorts those PRs into **Return to intern**, **Senior review** or **Quick review**, and drafts the feedback for the mentor to edit.

![BitReview flagging a copied solution with renamed variables](docs/demo.png)

## Deliverables

| Deliverable | Location |
|---|---|
| AI Opportunity Report | [reports/AI_Opportunity_Report.md](reports/AI_Opportunity_Report.md) |
| Technical Approach Report | [reports/Technical_Approach_Report.md](reports/Technical_Approach_Report.md) |
| Proof of concept | This repository (Streamlit app + CLI) |

## Run it

Python 3.10+. No API key needed.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py               # web demo at http://localhost:8501
python cli.py                      # or triage all sample PRs in the terminal
```

Optional: set `OPENAI_API_KEY` to have an LLM write the feedback draft. Without it a template is used.

## Try the samples

| Sample PR | What is in it | Result |
|---|---|---|
| `01_clean.py` | Working solution with tests | Quick review |
| `02_hardcoded_secret.py` | Database password in the source | Return to intern |
| `03_syntax_error.py` | Missing colon | Return to intern |
| `04_renamed_copy.py` | Another solution with variables and comments changed | Senior review (98% overlap) |
| `05_prompt_injection.py` | Comment telling the AI reviewer to approve the PR | Senior review |
| `06_no_tests.py` | No tests and a stray `print` | Quick review with warnings |

## How it works

1. **Checks**: secrets, syntax errors, missing tests, debug output, text aimed at an AI reviewer.
2. **Copy detection**: winnowing fingerprints over normalised tokens, with a threshold set per task.
3. **Routing**: plain rules. The LLM has no say in it.
4. **Feedback**: LLM or template draft. LLM comments that cite lines not in the PR are dropped.

## Evaluation

Copy detector on the public IR-Plag benchmark (460 pairs, 7 tasks):

| Threshold policy | Recall | False-positive rate |
|---|--:|--:|
| Global threshold | 31% | 7% |
| **Per-task threshold + 60% floor** | **47%** | **6%** |

It works very well on some assignments and not at all on highly constrained ones. Details and limitations are in the [technical report](reports/Technical_Approach_Report.md#5-evaluation-of-the-copy-detector).

```bash
pip install -r requirements-dev.txt
pytest                             # unit tests
python eval/evaluate.py            # reproduces the numbers above (~10 s)
```

## Layout

```
app.py              Streamlit demo
cli.py              Terminal demo
bitreview/          checks, similarity, router, reviewer, pipeline
eval/               evaluation script and saved results
samples/            demo task, 8 reference solutions, 6 sample PRs (synthetic)
tests/              unit tests
reports/            opportunity and technical reports
```

## Author

Vishwajit Patil
