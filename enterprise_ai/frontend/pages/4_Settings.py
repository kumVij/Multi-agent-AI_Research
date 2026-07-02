import streamlit as st
import requests

st.set_page_config(page_title="Settings", layout="wide")

st.title("Settings")

# ── Initialise defaults ───────────────────────────────────────────────────────
if "api_url" not in st.session_state:
    st.session_state.api_url = "http://localhost:8000"
if "api_key" not in st.session_state:
    st.session_state.api_key = "change-this-in-production"
if "default_language" not in st.session_state:
    st.session_state.default_language = "English"

# ── API connection ────────────────────────────────────────────────────────────
st.subheader("API Connection")

api_url = st.text_input("API URL", value=st.session_state.api_url)
api_key = st.text_input("API Key", value=st.session_state.api_key, type="password")

col_test, _ = st.columns([1, 3])
with col_test:
    if st.button("Test Connection"):
        try:
            r = requests.get(f"{api_url}/api/v1/health", timeout=5)
            if r.status_code == 200:
                st.success(f"Connected — {r.json().get('status', 'ok')}")
            else:
                st.error(f"Server returned {r.status_code}")
        except requests.exceptions.ConnectionError:
            st.error("Cannot reach the API server.")
        except Exception as e:
            st.error(str(e))

st.markdown("---")

# ── Research preferences ──────────────────────────────────────────────────────
st.subheader("Research Preferences")

LANGUAGES = ["English", "Hindi", "Tamil", "French", "Spanish", "German"]
default_language = st.selectbox(
    "Default Output Language",
    LANGUAGES,
    index=LANGUAGES.index(st.session_state.default_language),
)

st.markdown("---")

# ── Scheduler management ──────────────────────────────────────────────────────
st.subheader("Scheduled Research")

with st.expander("Add a new schedule"):
    sched_col1, sched_col2, sched_col3 = st.columns(3)
    with sched_col1:
        sched_topic = st.text_input("Topic", key="sched_topic")
    with sched_col2:
        sched_type = st.selectbox("Frequency", ["Daily", "Weekly"], key="sched_type")
    with sched_col3:
        sched_hour = st.number_input("Hour (0–23)", min_value=0, max_value=23, value=8, key="sched_hour")

    sched_day = None
    if sched_type == "Weekly":
        sched_day = st.selectbox(
            "Day of week",
            ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            key="sched_day",
        )

    if st.button("Create Schedule"):
        if not sched_topic.strip():
            st.warning("Please enter a topic.")
        else:
            try:
                if sched_type == "Daily":
                    r = requests.post(
                        f"{api_url}/api/v1/research/schedule/daily",
                        params={"topic": sched_topic, "hour": sched_hour},
                        headers={"X-API-Key": api_key},
                        timeout=5,
                    )
                else:
                    r = requests.post(
                        f"{api_url}/api/v1/research/schedule/weekly",
                        params={"topic": sched_topic, "day": sched_day, "hour": sched_hour},
                        headers={"X-API-Key": api_key},
                        timeout=5,
                    )
                if r.status_code == 200:
                    st.success(r.json().get("message", "Schedule created."))
                else:
                    st.error(f"Error {r.status_code}: {r.text}")
            except Exception as e:
                st.error(str(e))

try:
    r = requests.get(
        f"{api_url}/api/v1/research/schedules",
        headers={"X-API-Key": api_key},
        timeout=5,
    )
    schedules = r.json().get("schedules", [])
except Exception:
    schedules = []

if schedules:
    st.markdown("**Active schedules**")
    for sched in schedules:
        row_col1, row_col2 = st.columns([4, 1])
        with row_col1:
            next_run = sched.get("next_run", "—")
            st.markdown(f"`{sched['id']}` — next run: **{next_run[:16] if next_run else '—'}**")
        with row_col2:
            if st.button("Cancel", key=f"cancel_{sched['id']}"):
                try:
                    del_r = requests.delete(
                        f"{api_url}/api/v1/research/schedule/{sched['id']}",
                        headers={"X-API-Key": api_key},
                        timeout=5,
                    )
                    if del_r.status_code == 200:
                        st.success("Cancelled.")
                        st.rerun()
                    else:
                        st.error(f"Error {del_r.status_code}")
                except Exception as e:
                    st.error(str(e))
else:
    st.info("No active schedules.")

st.markdown("---")

# ── Save ──────────────────────────────────────────────────────────────────────
if st.button("Save Settings", type="primary"):
    st.session_state.api_url = api_url
    st.session_state.api_key = api_key
    st.session_state.default_language = default_language
    st.success("Settings saved for this session.")
