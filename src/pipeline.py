import uuid

from src.extraction import extract_indicator_evidence
from src.retrieval import retrieve_indicators


def extract_evidence(
    text: str,
    competency: str,
    es_client,
    ollama_client,
    text_id: str | None = None,
) -> dict:
    """Run retrieval and evidence extraction for one selected competency."""
    clean_text = text.strip()
    clean_competency = competency.strip()
    if not clean_text:
        raise ValueError("Transcript text cannot be empty.")
    if not clean_competency:
        raise ValueError("A competency must be selected.")

    retrieved = retrieve_indicators(
        text=clean_text,
        competency=clean_competency,
        es_client=es_client,
        ollama_client=ollama_client,
    )
    evidence_by_id = extract_indicator_evidence(
        text=clean_text,
        retrieved_indicators=retrieved,
        ollama_client=ollama_client,
    )

    behaviors = []
    for item in retrieved:
        evidence = evidence_by_id.get(item["indicator_id"], "")
        behaviors.append(
            {
                "KEY_BEHAVIOR_ID": item["indicator_id"],
                "KEY_BEHAVIOR_ITEM": item["behavioral_indicator"],
                "RETRIEVAL_SCORE": round(float(item["retrieval_score"]), 6),
                "EVIDENCE": evidence,
            }
        )

    total = len(behaviors)
    hits = sum(bool(item["EVIDENCE"]) for item in behaviors)
    sample = retrieved[0]

    return {
        "TEXT_ID": text_id or str(uuid.uuid4()),
        "COMPETENCY": clean_competency,
        "DEFINITION": sample.get("definition", ""),
        "CATEGORY": sample.get("category", ""),
        "SOURCE": sample.get("source", ""),
        "KEY_BEHAVIORS": behaviors,
        "RETRIEVED_KEY_BEHAVIOR_TOTAL": total,
        "KEY_BEHAVIOR_HITS": hits,
        "COVERAGE_PERCENTAGE": round((hits / total * 100), 2) if total else 0.0,
    }
