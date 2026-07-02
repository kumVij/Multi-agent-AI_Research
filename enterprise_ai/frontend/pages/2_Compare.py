import streamlit as st
import requests

st.set_page_config(page_title="Compare Reports", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.title("Compare Reports")
st.caption("Select two completed research reports to view them side by side.")

try:
    response = requests.get(f"{API_URL}/api/v1/research/jobs", timeout=5)
    response.raise_for_status()
    jobs = response.json().get("jobs", [])
except requests.exceptions.ConnectionError:
    st.error("Cannot connect to API server. Make sure `python main.py` is running.")
    st.stop()
except Exception as e:
    st.error(f"Failed to load jobs: {e}")
    st.stop()

completed = [j for j in jobs if j["status"] == "COMPLETED"]

if len(completed) < 2:
    st.info("You need at least two completed research reports to compare. Go to the main page to run more research.")
    st.stop()

options = {
    f"{j['topic']}  —  {(j.get('completed_at') or '')[:10]}": j
    for j in sorted(completed, key=lambda j: j.get("completed_at", ""), reverse=True)
}
labels = list(options.keys())

col_sel1, col_sel2 = st.columns(2)
with col_sel1:
    label_a = st.selectbox("Report A", labels, index=0, key="compare_a")
with col_sel2:
    label_b = st.selectbox("Report B", labels, index=min(1, len(labels) - 1), key="compare_b")

if label_a == label_b:
    st.warning("Please select two different reports.")
    st.stop()

job_a = options[label_a]
job_b = options[label_b]

result_a = job_a.get("result") or {}
result_b = job_b.get("result") or {}
report_a = result_a.get("final_report", "No report available.")
report_b = result_b.get("final_report", "No report available.")
scores_a = result_a.get("evaluation_scores") or {}
scores_b = result_b.get("evaluation_scores") or {}

st.markdown("---")

# ── Score comparison ──────────────────────────────────────────────────────────
if scores_a or scores_b:
    st.subheader("Quality Score Comparison")
    metrics = ["accuracy", "completeness", "clarity", "structure", "relevance", "overall"]
    cols = st.columns(len(metrics))
    for col, metric in zip(cols, metrics):
        val_a = scores_a.get(metric, 0) or 0
        val_b = scores_b.get(metric, 0) or 0
        delta = round(val_b - val_a, 1)
        col.metric(
            label=metric.capitalize(),
            value=f"A: {val_a}  B: {val_b}",
            delta=f"{delta:+.1f} (B vs A)",
        )
    st.markdown("---")

# ── Side-by-side reports ──────────────────────────────────────────────────────
left, right = st.columns(2)

with left:
    st.subheader(f"A — {job_a['topic']}")
    st.caption((job_a.get("completed_at") or "")[:10])
    st.markdown(report_a)

with right:
    st.subheader(f"B — {job_b['topic']}")
    st.caption((job_b.get("completed_at") or "")[:10])
    st.markdown(report_b)
