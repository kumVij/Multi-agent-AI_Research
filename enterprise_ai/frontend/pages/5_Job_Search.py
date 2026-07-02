# frontend/pages/5_Job_Search.py
import time
import requests
import streamlit as st

st.set_page_config(page_title="Job Search", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.title("Job Search Agent")
st.caption("Find jobs at any company or government openings across India")

search_type = st.radio(
    "What are you looking for?",
    ["Company Jobs", "Government Jobs (India)", "General Search"],
    horizontal=True,
)

type_map = {
    "Company Jobs": "company",
    "Government Jobs (India)": "government",
    "General Search": "general",
}

if search_type == "Company Jobs":
    placeholder = "e.g. TCS software engineer, Infosys data analyst, Google SWE"
elif search_type == "Government Jobs (India)":
    placeholder = "e.g. SSC CGL 2026, UPSC IAS, Railway Group D, IBPS PO"
else:
    placeholder = "e.g. remote Python developer, Mumbai marketing manager"

query = st.text_input("Search Query", placeholder=placeholder)

col1, _ = st.columns([1, 3])
with col1:
    search_clicked = st.button("Search Jobs", type="primary", use_container_width=True)

if search_clicked:
    if not query.strip():
        st.warning("Please enter a search query.")
        st.stop()

    with st.spinner("Submitting job search..."):
        try:
            response = requests.post(
                f"{API_URL}/api/v1/jobs/search",
                json={"query": query, "search_type": type_map[search_type]},
                timeout=30,
            )
        except requests.exceptions.ConnectionError:
            st.error(
                "Cannot connect to the API server. "
                "Make sure `python main.py` is running on port 8000."
            )
            st.stop()
        except Exception as e:
            st.error(f"Request failed: {e}")
            st.stop()

        if response.status_code == 404:
            st.error(
                "The `/api/v1/jobs/search` endpoint does not exist yet. "
                "You need to add a job-search route to the backend before using this page."
            )
            st.stop()

        if response.status_code != 200:
            st.error(f"Server error {response.status_code}: {response.text}")
            st.stop()

    data = response.json()
    job_id = data.get("data", {}).get("job_id")
    if not job_id:
        st.error(f"Unexpected response: {data}")
        st.stop()

    st.info(f"Searching… Job ID: `{job_id}`")

    status_slot = st.empty()
    max_polls = 60
    poll = 0

    with st.spinner("Agents searching job portals..."):
        while poll < max_polls:
            try:
                status_response = requests.get(
                    f"{API_URL}/api/v1/jobs/status/{job_id}",
                    timeout=10,
                )
                status_data = status_response.json()
            except Exception as e:
                status_slot.warning(f"Polling error: {e} — retrying...")
                time.sleep(3)
                poll += 1
                continue

            status = status_data.get("status", "UNKNOWN")
            status_slot.markdown(f"**Status:** `{status}`")

            if status == "COMPLETED":
                result = status_data.get("result", {})
                listings = result.get("job_listings", "No results found.")

                st.success("Job search complete")
                st.markdown("---")
                st.markdown(listings)
                st.download_button(
                    "Download Results",
                    listings,
                    file_name=f"jobs_{query.replace(' ', '_')}.md",
                    mime="text/markdown",
                )
                break

            elif status == "FAILED":
                st.error(f"Search failed: {status_data.get('error', 'Unknown error')}")
                break

            time.sleep(3)
            poll += 1
        else:
            st.error("Timed out waiting for results. Check the API server logs.")
