from src.config import get_embedding_model, get_index_name, get_top_k


def embed_transcript(text: str, ollama_client) -> list[float]:
    """Create one query embedding for the transcript."""
    response = ollama_client.embed(
        model=get_embedding_model(),
        input=text,
        keep_alive="10m",
    )
    embeddings = (
        response.get("embeddings", [])
        if isinstance(response, dict)
        else response.embeddings
    )
    if not embeddings or not embeddings[0]:
        raise RuntimeError("Ollama returned an empty transcript embedding.")
    return embeddings[0]


def retrieve_indicators(
    text: str,
    competency: str,
    es_client,
    ollama_client,
    top_k: int | None = None,
) -> list[dict]:
    """Retrieve KBI documents filtered to exactly one selected competency."""
    if not competency or not competency.strip():
        raise ValueError("Select a competency before running evidence extraction.")

    query_vector = embed_transcript(text, ollama_client)
    result_limit = top_k if top_k is not None else get_top_k()
    if result_limit < 1:
        raise ValueError("top_k must be at least 1.")

    response = es_client.search(
        index=get_index_name(),
        knn={
            "field": "embedding",
            "query_vector": query_vector,
            "k": result_limit,
            "num_candidates": max(25, result_limit * 5),
            "filter": {"term": {"competency": competency}},
        },
        size=result_limit,
        source={"excludes": ["embedding", "embedding_text"]},
    )

    retrieved = []
    for hit in response.get("hits", {}).get("hits", []):
        item = dict(hit.get("_source", {}))
        item["retrieval_score"] = float(hit.get("_score") or 0.0)
        retrieved.append(item)

    if not retrieved:
        raise RuntimeError(
            f"No behavioral indicators were retrieved for competency '{competency}'."
        )

    # Defensive check: do not allow another competency into the extraction prompt.
    unexpected = [item for item in retrieved if item.get("competency") != competency]
    if unexpected:
        raise RuntimeError("Elasticsearch returned indicators outside the selected competency.")

    return retrieved
