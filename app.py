import uuid

import streamlit as st
from dotenv import load_dotenv

from src.clients import create_clients
from src.knowledge_base import get_competencies, validate_knowledge_base
from src.pipeline import extract_evidence

load_dotenv()

st.set_page_config(
    page_title="Competency Evidence Extractor",
    page_icon="🧩",
    layout="wide",
)


@st.cache_resource
def get_clients():
    return create_clients()


@st.cache_data(ttl=60)
def load_competency_options(_es_client):
    return get_competencies(_es_client)


st.title("Competency Evidence Extractor")
st.caption(
    "Select one competency and provide an interview transcript to retrieve its "
    "behavioral indicators and extract supporting evidence."
)

try:
    es_client, ollama_client = get_clients()
    validate_knowledge_base(es_client)
    competencies = load_competency_options(es_client)
except Exception as exc:
    st.error(f"The application is not ready: {exc}")
    st.info(
        "Start Elasticsearch and Ollama, preload the knowledge base, and check "
        "the settings in your .env file. See README.md for instructions."
    )
    st.stop()

with st.form("transcript_form"):
    selected_competency = st.selectbox(
        "Competency",
        options=competencies,
        help="Options are loaded directly from the pre-indexed Elasticsearch knowledge base.",
    )
    text = st.text_area(
        "Text",
        placeholder="Paste the interview transcript here...",
        height=280,
    )
    submitted = st.form_submit_button("Extract evidence", type="primary")

if submitted:
    if not text.strip():
        st.warning("Please enter a transcript.")
    else:
        try:
            with st.spinner(f"Retrieving indicators for {selected_competency} and extracting evidence..."):
                text_id = str(uuid.uuid4())
                result = extract_evidence(
                    text=text,
                    competency=selected_competency,
                    text_id=text_id,
                    es_client=es_client,
                    ollama_client=ollama_client,
                )
            st.session_state["latest_result"] = result
        except Exception as exc:
            st.error(f"Extraction failed: {exc}")

result = st.session_state.get("latest_result")
if result:
    st.divider()
    st.subheader("Extraction result")
    st.caption(f"Text ID: `{result['TEXT_ID']}`")
    st.markdown(f"**Competency:** {result['COMPETENCY']}")
    st.write(result["DEFINITION"])
    st.caption(f"{result.get('CATEGORY', '')} · Source: {result.get('SOURCE', '')}")

    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Retrieved indicators", result["RETRIEVED_KEY_BEHAVIOR_TOTAL"])
    metric2.metric("Indicators with evidence", result["KEY_BEHAVIOR_HITS"])
    metric3.metric("Evidence coverage", f"{result['COVERAGE_PERCENTAGE']:.1f}%")

    for behavior in result["KEY_BEHAVIORS"]:
        with st.container(border=True):
            st.markdown(f"**{behavior['KEY_BEHAVIOR_ID']}**")
            st.write(behavior["KEY_BEHAVIOR_ITEM"])
            st.caption(f"Elasticsearch retrieval score: {behavior['RETRIEVAL_SCORE']:.4f}")
            if behavior["EVIDENCE"]:
                st.markdown("**Extracted evidence**")
                st.write(behavior["EVIDENCE"])
            else:
                st.caption("No supporting evidence found in the transcript.")

    with st.expander("Raw JSON output"):
        st.json(result)
