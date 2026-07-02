import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Analytics", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.title("Research Analytics")

try:
    response = requests.get(f"{API_URL}/api/v1/research/jobs", timeout=5)
    response.raise_for_status()
    jobs = response.json().get("jobs", [])
except requests.exceptions.ConnectionError:
    st.error("Cannot connect to API server. Make sure `python main.py` is running.")
    st.stop()
except Exception as e:
    st.error(f"Failed to load analytics: {e}")
    st.stop()

if not jobs:
    st.info("No research data yet.")
    st.stop()

# ── Status breakdown ──────────────────────────────────────────────────────────
status_counts = {}
for job in jobs:
    status = job["status"]
    status_counts[status] = status_counts.get(status, 0) + 1

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Jobs", len(jobs))
col2.metric("Completed", status_counts.get("COMPLETED", 0))
col3.metric("Failed", status_counts.get("FAILED", 0))
col4.metric("Running / Pending", status_counts.get("RUNNING", 0) + status_counts.get("PENDING", 0))

st.markdown("---")

# ── Topics researched ─────────────────────────────────────────────────────────
st.subheader("Topics Researched")
topics = [j["topic"] for j in jobs if j.get("topic")]
df = pd.DataFrame({"topic": topics})
topic_counts = df["topic"].value_counts().reset_index()
topic_counts.columns = ["topic", "count"]
st.dataframe(topic_counts, use_container_width=True, hide_index=True)

# ── Quality scores ────────────────────────────────────────────────────────────
scores = []
for job in jobs:
    result = job.get("result") or {}
    eval_scores = result.get("evaluation_scores") or {}
    if eval_scores.get("overall"):
        scores.append({
            "topic": job["topic"],
            "accuracy": eval_scores.get("accuracy", 0),
            "completeness": eval_scores.get("completeness", 0),
            "clarity": eval_scores.get("clarity", 0),
            "structure": eval_scores.get("structure", 0),
            "relevance": eval_scores.get("relevance", 0),
            "overall": eval_scores["overall"],
        })

if scores:
    st.markdown("---")
    st.subheader("Quality Scores")
    score_df = pd.DataFrame(scores)
    st.bar_chart(score_df.set_index("topic")["overall"])

    with st.expander("Full score breakdown"):
        st.dataframe(score_df, use_container_width=True, hide_index=True)

    avg = score_df["overall"].mean()
    best = score_df.loc[score_df["overall"].idxmax(), "topic"]
    st.caption(f"Average quality score: **{avg:.1f}/10** — Best report: **{best}**")

# ── Active schedules ──────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("Active Schedules")

API_KEY = st.session_state.get("api_key", "change-this-in-production")
try:
    sched_resp = requests.get(
        f"{API_URL}/api/v1/research/schedules",
        headers={"X-API-Key": API_KEY},
        timeout=5,
    )
    schedules = sched_resp.json().get("schedules", [])
    if schedules:
        sched_df = pd.DataFrame(schedules)
        st.dataframe(sched_df, use_container_width=True, hide_index=True)
    else:
        st.info("No active schedules.")
except Exception:
    st.info("Could not load schedules.")
