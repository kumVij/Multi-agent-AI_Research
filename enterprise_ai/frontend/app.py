# frontend/app.py
import time
import requests
import streamlit as st

st.set_page_config(
    page_title="Enterprise AI Research",
    layout="wide",
)

# ── Settings from session state (set in 4_Settings.py) ───────────────────────
if "api_url" not in st.session_state:
    st.session_state.api_url = "http://localhost:8000"
if "api_key" not in st.session_state:
    st.session_state.api_key = "change-this-in-production"
if "default_language" not in st.session_state:
    st.session_state.default_language = "English"

API_URL = st.session_state.api_url
API_KEY = st.session_state.api_key

st.title("Enterprise AI Research Assistant")
st.caption("Powered by CrewAI + AutoGen + PhiData + LangGraph")

# ── Input ─────────────────────────────────────────────────────────────────────
LANGUAGES = ["English", "Hindi", "Tamil", "French", "Spanish", "German"]
default_lang_idx = LANGUAGES.index(st.session_state.default_language)

col1, col2 = st.columns([3, 1])
with col1:
    topic = st.text_input(
        "Enter Research Topic",
        placeholder="e.g. LangGraph, Agentic AI, Machine Learning"
    )
with col2:
    language = st.selectbox("Output Language", LANGUAGES, index=default_lang_idx)

if st.button("Start Research", type="primary", use_container_width=True):

    if not topic.strip():
        st.warning("Please enter a topic.")
        st.stop()

    # ── Submit job ────────────────────────────────────────────────────────────
    with st.spinner("Submitting research job..."):
        try:
            response = requests.post(
                f"{API_URL}/api/v1/research",
                json={"topic": topic, "language": language},
                headers={"X-API-Key": API_KEY},
                timeout=30
            )
            response.raise_for_status()
        except requests.exceptions.ConnectionError:
            st.error("Cannot connect to API server. Make sure `python main.py` is running.")
            st.stop()
        except Exception as e:
            st.error(f"Failed to submit job: {e}")
            st.stop()

    data = response.json()
    job_id = data.get("data", {}).get("job_id")

    if not job_id:
        st.error(f"No job_id in response: {data}")
        st.stop()

    st.info(f"Job submitted — ID: `{job_id}`")

    # ── Progress display ──────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("Agent Progress")

    agent_order = ["research", "analysis", "critic", "citation", "translation", "writer", "evaluator"]
    agent_labels = {
        "research":    "🔍 Research Agent    — searching web + drafting report",
        "analysis":    "📊 Analysis Agent    — finding patterns + insights",
        "critic":      "🔎 Critic Agent      — reviewing quality",
        "citation":    "📚 Citation Agent    — adding references",
        "translation": "🌐 Translation Agent — translating output",
        "writer":      "✍️  Writer Agent      — polishing final report",
        "evaluator":   "⚖️  Evaluator Agent   — scoring quality",
    }

    agent_slots = {}
    for agent in agent_order:
        agent_slots[agent] = st.empty()
        agent_slots[agent].markdown(f"⏳ {agent_labels[agent]}")

    status_slot = st.empty()
    completed_agents = set()

    # ── Polling loop ──────────────────────────────────────────────────────────
    max_polls = 120
    poll_count = 0

    while poll_count < max_polls:
        try:
            status_response = requests.get(
                f"{API_URL}/api/v1/research/status/{job_id}",
                timeout=10
            )
            status_data = status_response.json()
        except Exception as e:
            status_slot.warning(f"Polling error: {e} — retrying...")
            time.sleep(3)
            poll_count += 1
            continue

        status = status_data.get("status", "UNKNOWN")
        status_slot.markdown(f"**Pipeline Status:** `{status}`")

        result = status_data.get("result") or {}
        execution_log = result.get("execution_log", [])

        for entry in execution_log:
            agent_name = entry.get("agent", "")
            if agent_name in agent_slots and agent_name not in completed_agents:
                completed_agents.add(agent_name)
                agent_slots[agent_name].markdown(f"✅ {agent_labels.get(agent_name, agent_name)}")

        if status == "COMPLETED":
            for agent in agent_order:
                if agent not in completed_agents:
                    agent_slots[agent].markdown(
                        f"⏭️ {agent_labels.get(agent, agent)} *(skipped)*"
                    )

            final_report = result.get("final_report", "")

            if not final_report:
                st.warning("Job completed but no report was generated.")
                st.json(status_data)
                break

            st.success("Research Complete")
            st.markdown("---")

            scores = result.get("evaluation_scores")
            if scores:
                st.subheader("Report Quality Evaluation")
                colA, colB, colC, colD, colE, colF = st.columns(6)
                colA.metric("Accuracy", scores.get("accuracy", "-"))
                colB.metric("Completeness", scores.get("completeness", "-"))
                colC.metric("Clarity", scores.get("clarity", "-"))
                colD.metric("Structure", scores.get("structure", "-"))
                colE.metric("Relevance", scores.get("relevance", "-"))
                colF.metric("Overall", scores.get("overall", "-"))
                st.caption(f"**Summary**: {scores.get('summary', '')}")
                st.markdown("---")

            st.subheader(f"Research Report: {topic}")
            st.markdown(final_report)

            with st.expander("View Execution Log"):
                for entry in execution_log:
                    st.markdown(
                        f"**{entry.get('agent','?').capitalize()}** "
                        f"— {entry.get('status','?')} "
                        f"at `{entry.get('timestamp','?')}`"
                    )

            with st.expander("View Raw Job Data"):
                st.json(status_data)

            break

        elif status == "FAILED":
            error = status_data.get("error", "Unknown error")
            st.error(f"Pipeline failed: {error}")
            with st.expander("View Full Error Details"):
                st.json(status_data)
            break

        time.sleep(3)
        poll_count += 1

    else:
        st.error("Timed out after 6 minutes. Check the API server logs.")
