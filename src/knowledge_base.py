from elasticsearch import Elasticsearch

from src.config import get_embedding_model, get_elasticsearch_url, get_index_name


def validate_knowledge_base(es_client: Elasticsearch) -> None:
    """Validate Elasticsearch connectivity, index existence, and embedding model."""
    if not es_client.ping():
        raise ConnectionError(
            f"Cannot connect to Elasticsearch at {get_elasticsearch_url()}."
        )

    index_name = get_index_name()
    if not es_client.indices.exists(index=index_name):
        raise RuntimeError(
            f"Elasticsearch index '{index_name}' does not exist. "
            "Run `python index_knowledge_base.py` first."
        )

    mapping_response = es_client.indices.get_mapping(index=index_name)
    mapping = mapping_response[index_name]["mappings"]
    indexed_model = mapping.get("_meta", {}).get("embedding_model")
    configured_model = get_embedding_model()

    if indexed_model and indexed_model != configured_model:
        raise RuntimeError(
            f"The index was built with embedding model '{indexed_model}', "
            f"but .env specifies '{configured_model}'. Rebuild the index with "
            "`python index_knowledge_base.py --recreate`."
        )


def get_competencies(es_client: Elasticsearch) -> list[str]:
    """Read available competency names from the preloaded Elasticsearch index."""
    response = es_client.search(
        index=get_index_name(),
        size=0,
        aggs={
            "competencies": {
                "terms": {
                    "field": "competency",
                    "size": 100,
                    "order": {"_key": "asc"},
                }
            }
        },
    )
    buckets = response.get("aggregations", {}).get("competencies", {}).get("buckets", [])
    competencies = [str(bucket["key"]) for bucket in buckets]
    if not competencies:
        raise RuntimeError(
            f"No competencies were found in Elasticsearch index '{get_index_name()}'. "
            "Rebuild the knowledge base with index_knowledge_base.py."
        )
    return competencies
