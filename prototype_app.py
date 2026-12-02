"""Static Streamlit prototype for Competency Evidence Extractor.

This file is self-contained and does not connect to Elasticsearch or Ollama.
Run it with: streamlit run prototype_app.py
"""

import streamlit as st


# -----------------------------------------------------------------------------
# Static example data
# Replace these values when preparing a different prototype example.
# -----------------------------------------------------------------------------

REPOSITORY_URL = "https://github.com/imfdlh/evidence-extractor"

SAMPLE_COMPETENCY = "PLANNING & ORGANIZING / TIME MANAGEMENT"

SAMPLE_TEXT = (
    "I prepared a short slide deck. I presented the problem first, then student "
    "feedback, the two format options, and finally the proposed schedule and "
    "responsibilities. Afterward, I asked, \"Which part of this plan might be "
    "difficult to implement?\" One member was still unsure about the booth "
    "arrangement, so I showed a simple floor plan and explained the participant "
    "flow. I asked them to describe how they understood it so I could check "
    "whether my explanation was clear.\n\n"
    "There was also a disagreement about the event backdrop. The publication "
    "team wanted a large printed backdrop, but the finance team said the "
    "remaining budget was insufficient. I suggested a smaller banner combined "
    "with a reusable display board we already owned. The publication team could "
    "still display the event identity, and the finance team could stay within "
    "budget. Both teams accepted the option. I shared the updated dimensions "
    "and vendor details so everyone worked from the same information."
)

SAMPLE_RESULT = {
    "TEXT_ID": "b9de241e-f385-42a8-8437-b35585aec125",
    "COMPETENCY": SAMPLE_COMPETENCY,
    "DEFINITION": (
        "Establishes a systematic course of action for self or others to ensure "
        "accomplishment of a specific objective. Sets priorities, goals, and "
        "timetables to achieve maximum productivity."
    ),
    "CATEGORY": "GENERAL COMPETENCIES",
    "SOURCE": "https://performance.syr.edu/competency-library",
    "KEY_BEHAVIORS": [
        {
            "KEY_BEHAVIOR_ID": "PLANNING-ORGANIZING-TIME-MANAGEMENT-01",
            "KEY_BEHAVIOR_ITEM": (
                "Develops or uses systems to organize and keep track of "
                "information (e.g., “to-do” lists, appointment calendars, "
                "follow-up file systems)."
            ),
            "RETRIEVAL_SCORE": 0.650218,
            "EVIDENCE": (
                "I prepared a short slide deck. I presented the problem first, "
                "then student feedback, the two format options, and finally "
                "the proposed schedule and responsibilities."
            ),
        },
        {
            "KEY_BEHAVIOR_ID": "PLANNING-ORGANIZING-TIME-MANAGEMENT-04",
            "KEY_BEHAVIOR_ITEM": (
                "Keeps clear, detailed records of activities related to "
                "accomplishing stated objectives."
            ),
            "RETRIEVAL_SCORE": 0.644473,
            "EVIDENCE": "",
        },
        {
            "KEY_BEHAVIOR_ID": "PLANNING-ORGANIZING-TIME-MANAGEMENT-05",
            "KEY_BEHAVIOR_ITEM": "Knows status of one’s own work at all times.",
            "RETRIEVAL_SCORE": 0.642734,
            "EVIDENCE": "",
        },
        {
            "KEY_BEHAVIOR_ID": "PLANNING-ORGANIZING-TIME-MANAGEMENT-02",
            "KEY_BEHAVIOR_ITEM": (
                "Sets priorities with an appropriate sense of what is most "
                "important and plans with an appropriate and realistic sense "
                "of the time demand involved."
            ),
            "RETRIEVAL_SCORE": 0.642357,
            "EVIDENCE": (
                "I asked, \"Which part of this plan might be difficult to "
                "implement?\" One member was still unsure about the booth "
                "arrangement, so I showed a simple floor plan and explained "
                "the participant flow."
            ),
        },
        {
            "KEY_BEHAVIOR_ID": "PLANNING-ORGANIZING-TIME-MANAGEMENT-03",
            "KEY_BEHAVIOR_ITEM": (
                "Keeps track of activities completed and yet to do, to "
                "accomplish stated objectives."
            ),
            "RETRIEVAL_SCORE": 0.638861,
            "EVIDENCE": (
                "I asked them to describe how they understood it so I could "
                "check whether my explanation was clear."
            ),
        },
    ],
    "RETRIEVED_KEY_BEHAVIOR_TOTAL": 5,
    "KEY_BEHAVIOR_HITS": 3,
    "COVERAGE_PERCENTAGE": 60.0,
}


# -----------------------------------------------------------------------------
# Streamlit page
# -----------------------------------------------------------------------------

st.set_page_config(
    page_title="Competency Evidence Extractor | Prototype",
    page_icon="🧩",
    layout="wide",
)

st.title("Competency Evidence Extractor")
st.caption(
    "Select one competency and provide an interview transcript to retrieve its "
    "behavioral indicators and extract supporting evidence."
)

st.info(
    "Prototype preview — this page displays a static example result. "
    "It does not run Elasticsearch retrieval or Ollama inference."
)

with st.form("prototype_transcript_form"):
    st.selectbox(
        "Competency",
        options=[SAMPLE_COMPETENCY],
        index=0,
        disabled=True,
    )
    st.text_area(
        "Text",
        value=SAMPLE_TEXT,
        height=280,
        disabled=True,
    )
    st.form_submit_button("Extract evidence", type="primary", disabled=True)

st.divider()
st.subheader("Extraction result")
st.caption(f"Text ID: `{SAMPLE_RESULT['TEXT_ID']}`")
st.markdown(f"**Competency:** {SAMPLE_RESULT['COMPETENCY']}")
st.write(SAMPLE_RESULT["DEFINITION"])
st.caption(
    f"{SAMPLE_RESULT['CATEGORY']} · Source: "
    f"[{SAMPLE_RESULT['SOURCE']}]({SAMPLE_RESULT['SOURCE']})"
)

metric1, metric2, metric3 = st.columns(3)
metric1.metric("Retrieved indicators", SAMPLE_RESULT["RETRIEVED_KEY_BEHAVIOR_TOTAL"])
metric2.metric("Indicators with evidence", SAMPLE_RESULT["KEY_BEHAVIOR_HITS"])
metric3.metric("Evidence coverage", f"{SAMPLE_RESULT['COVERAGE_PERCENTAGE']:.1f}%")

for behavior in SAMPLE_RESULT["KEY_BEHAVIORS"]:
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
    st.json(SAMPLE_RESULT)

st.divider()
st.markdown(
    "**Run the application locally**  \n"
    "The live version requires a local Elasticsearch instance and Ollama. "
    f"See the [GitHub repository]({REPOSITORY_URL}) for setup instructions."
)
