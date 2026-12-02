import json

from src.config import get_chat_model

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "indicator_id": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["indicator_id", "evidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["results"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You are an evidence extractor for competency-based interviews.

Identify the strongest evidence passage for each supplied behavioral indicator.

Rules:
1. Use only statements explicitly present in the transcript. Never invent details.
2. Return at most ONE evidence passage per indicator.
3. Copy the evidence verbatim from the transcript. Do not paraphrase, translate, or embellish it.
4. The passage must demonstrate the specific behavioral indicator, not merely mention the same topic.
5. Prefer a concise passage with enough context to understand the candidate's action and outcome.
6. If the transcript contains no supporting evidence, return an empty string for that indicator.
7. Return every supplied indicator_id exactly once. Do not create or rename IDs.
8. Return only JSON matching the required schema. Do not include explanations or reasoning.
"""


def extract_indicator_evidence(text: str, retrieved_indicators: list[dict], ollama_client) -> dict[str, str]:
    """Ask the local chat model for one verbatim evidence passage per retrieved KBI."""
    if not retrieved_indicators:
        raise ValueError("No behavioral indicators were supplied for extraction.")

    context = [
        {
            "indicator_id": item["indicator_id"],
            "competency": item["competency"],
            "definition": item["definition"],
            "behavioral_indicator": item["behavioral_indicator"],
        }
        for item in retrieved_indicators
    ]
    user_message = (
        "INTERVIEW TRANSCRIPT:\n"
        f"{text}\n\n"
        "SELECTED COMPETENCY BEHAVIORAL INDICATORS:\n"
        f"{json.dumps(context, ensure_ascii=False, indent=2)}\n\n"
        "For each indicator, return the single strongest verbatim supporting passage, "
        "or an empty string if no support is present."
    )

    response = ollama_client.chat(
        model=get_chat_model(),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        format=OUTPUT_SCHEMA,
        options={"temperature": 0, "num_predict": 800},
        think=False,
        keep_alive="10m",
        stream=False,
    )

    message = response.get("message", {}) if isinstance(response, dict) else response.message
    content = message.get("content", "") if isinstance(message, dict) else message.content
    if not content:
        raise RuntimeError("Ollama returned an empty response. Check the chat model and Ollama logs.")

    parsed = json.loads(content)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("results"), list):
        raise ValueError("Ollama response does not match the expected JSON structure.")

    valid_ids = {item["indicator_id"] for item in retrieved_indicators}
    evidence_by_id = {indicator_id: "" for indicator_id in valid_ids}
    for item in parsed["results"]:
        indicator_id = item.get("indicator_id")
        if indicator_id in valid_ids:
            evidence_by_id[indicator_id] = str(item.get("evidence", "")).strip()

    return evidence_by_id
