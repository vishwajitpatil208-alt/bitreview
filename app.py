"""BitReview demo. Run with:  streamlit run app.py"""

import os

import streamlit as st

from bitreview.pipeline import SAMPLES, load_references, triage
from bitreview.router import QUICK, RETURN, SENIOR

st.set_page_config(page_title="BitReview", layout="wide")
st.title("BitReview")
st.caption("First-pass triage for BitElevate pull requests. The mentor makes every final call.")

samples = {p.name: p for p in sorted((SAMPLES / "submissions").glob("*.py"))}

left, right = st.columns([1.05, 1], gap="large")

with left:
    source = st.radio("Submission", ["Sample PR", "Paste code or diff"], horizontal=True)
    if source == "Sample PR":
        choice = st.selectbox("Sample", list(samples), index=3)
        text = samples[choice].read_text()
        st.code(text, language="python", line_numbers=True, height=520)
    else:
        text = st.text_area("Python file or unified diff", height=520)

    with st.expander("Task brief and copy check"):
        task = st.text_area("Task given to the intern", (SAMPLES / "task.md").read_text(), height=210)
        use_refs = st.checkbox(
            "Compare with the 8 reference solutions for the demo task",
            value=True,
            help="Switch off if the pasted code is for a different task.",
        )

with right:
    if not text.strip():
        st.info("Paste a submission to see the result.")
        st.stop()

    report = triage(text, task, load_references() if use_refs else None)

    banner = {RETURN: st.error, SENIOR: st.warning, QUICK: st.success}[report.decision.route]
    banner(f"**{report.decision.route}**\n\n" + "\n".join(f"- {r}" for r in report.decision.reasons))

    st.subheader("Automated checks")
    if report.findings:
        st.dataframe(
            [{"severity": f.severity, "rule": f.rule, "line": str(f.line) if f.line else "", "detail": f.message}
             for f in report.findings],
            hide_index=True, width="stretch",
        )
    else:
        st.write("No findings.")

    st.subheader("Copy check")
    c = report.copy
    if c.checked:
        a, b = st.columns(2)
        a.metric(f"Overlap with {c.source}", f"{c.similarity:.0%}")
        b.metric("Flag level for this task", f"{c.threshold:.0%}")
        if c.flagged:
            with st.expander(f"View {c.source}"):
                st.code(load_references()[c.source], language="python", line_numbers=True)
    else:
        st.write(f"Skipped: {c.note}.")

    st.subheader("Feedback draft")
    st.text_area("Edit before sending", report.feedback, height=190, key=f"fb-{hash(text)}")
    st.caption(f"Source: {report.feedback_source}. "
               + ("" if os.getenv("OPENAI_API_KEY") else "Set OPENAI_API_KEY for an LLM-written draft."))
