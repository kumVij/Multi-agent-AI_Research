import streamlit as st
import requests

st.set_page_config(page_title="Research History", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")
API_KEY = st.session_state.get("api_key", "change-this-in-production")

st.title("Research History")

try:
    response = requests.get(f"{API_URL}/api/v1/research/jobs", timeout=5)
    response.raise_for_status()
    jobs = response.json().get("jobs", [])
except requests.exceptions.ConnectionError:
    st.error("Cannot connect to API server. Make sure `python main.py` is running.")
    st.stop()
except Exception as e:
    st.error(f"Failed to load history: {e}")
    st.stop()

completed = [j for j in jobs if j["status"] == "COMPLETED"]
failed = [j for j in jobs if j["status"] == "FAILED"]
running = [j for j in jobs if j["status"] in ("PENDING", "RUNNING")]

col1, col2, col3 = st.columns(3)
col1.metric("Completed", len(completed))
col2.metric("Running / Pending", len(running))
col3.metric("Failed", len(failed))

st.markdown("---")

if not completed:
    st.info("No completed research yet. Go to the main page to start.")
else:
    st.subheader(f"{len(completed)} Completed Reports")

    for job in sorted(completed, key=lambda j: j.get("completed_at", ""), reverse=True):
        result = job.get("result") or {}
        scores = result.get("evaluation_scores") or {}
        overall = scores.get("overall", "—")
        date = (job.get("completed_at") or "")[:10] or "Unknown date"

        header = f"📄 {job['topic']}  —  {date}  —  Score: {overall}/10"

        with st.expander(header):
            report = result.get("final_report", "No report available.")
            st.markdown(report)

            col1, col2, col3 = st.columns(3)
            session_id = result.get("session_id", "")

            with col1:
                if st.button("Export PDF", key=f"pdf_{job['job_id']}"):
                    r = requests.get(
                        f"{API_URL}/api/v1/research/{session_id}/export/pdf",
                        headers={"X-API-Key": API_KEY},
                    )
                    if r.status_code == 200:
                        st.download_button(
                            "⬇ Download PDF",
                            r.content,
                            file_name=f"{job['topic']}.pdf",
                            key=f"dl_pdf_{job['job_id']}",
                        )
                    else:
                        st.warning("PDF export not available yet.")

            with col2:
                if st.button("Export DOCX", key=f"docx_{job['job_id']}"):
                    r = requests.get(
                        f"{API_URL}/api/v1/research/{session_id}/export/docx",
                        headers={"X-API-Key": API_KEY},
                    )
                    if r.status_code == 200:
                        st.download_button(
                            "⬇ Download DOCX",
                            r.content,
                            file_name=f"{job['topic']}.docx",
                            key=f"dl_docx_{job['job_id']}",
                        )
                    else:
                        st.warning("DOCX export not available yet.")

            with col3:
                if scores:
                    st.metric("Quality Score", f"{overall}/10")

            if scores:
                with st.expander("View detailed scores", expanded=False):
                    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
                    sc1.metric("Accuracy", scores.get("accuracy", "—"))
                    sc2.metric("Completeness", scores.get("completeness", "—"))
                    sc3.metric("Clarity", scores.get("clarity", "—"))
                    sc4.metric("Structure", scores.get("structure", "—"))
                    sc5.metric("Relevance", scores.get("relevance", "—"))
                    st.caption(scores.get("summary", ""))

if failed:
    st.markdown("---")
    st.subheader(f"{len(failed)} Failed Jobs")
    for job in failed:
        with st.expander(f"❌ {job['topic']} — {(job.get('completed_at') or '')[:10]}"):
            st.error(job.get("error", "Unknown error"))
