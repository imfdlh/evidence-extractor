import argparse
import os
import re
from pathlib import Path

import ollama
import pandas as pd
from dotenv import load_dotenv
from elasticsearch import Elasticsearch, helpers

load_dotenv()

REQUIRED_COLUMNS = {
    "competency",
    "definition",
    "behavioral_indicator",
    "category",
    "source",
}


def indicator_slug(value):
    return re.sub(r"[^A-Z0-9]+", "-", value.upper()).strip("-")


def load_documents(csv_path):
    dataframe = pd.read_csv(csv_path).fillna("")
    missing = REQUIRED_COLUMNS - set(dataframe.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")

    for column in REQUIRED_COLUMNS:
        dataframe[column] = dataframe[column].astype(str).str.strip()
    if (dataframe[["competency", "definition", "behavioral_indicator"]] == "").any().any():
        raise ValueError("CSV contains an empty competency, definition, or behavioral_indicator.")

    dataframe["indicator_number"] = dataframe.groupby("competency", sort=False).cumcount() + 1
    documents = []
    for row in dataframe.to_dict(orient="records"):
        indicator_id = f"{indicator_slug(row['competency'])}-{row['indicator_number']:02d}"
        embedding_text = (
            f"Competency: {row['competency']}\n"
            f"Definition: {row['definition']}\n"
            f"Behavioral indicator: {row['behavioral_indicator']}"
        )
        documents.append(
            {
                "indicator_id": indicator_id,
                "competency": row["competency"],
                "definition": row["definition"],
                "behavioral_indicator": row["behavioral_indicator"],
                "category": row["category"],
                "source": row["source"],
                "indicator_number": int(row["indicator_number"]),
                "embedding_text": embedding_text,
            }
        )
    return documents


def main():
    parser = argparse.ArgumentParser(description="Index the competency/KBI CSV into Elasticsearch.")
    parser.add_argument(
        "--csv",
        default="data/syracuse_campus_org_competencies.csv",
        help="Path to the competency CSV.",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Delete and recreate the index before indexing. Use this if the embedding model changes.",
    )
    args = parser.parse_args()

    index_name = os.getenv("ELASTICSEARCH_INDEX", "campus-competency-kbi")
    es_url = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    embedding_model = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b")
    batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))

    es = Elasticsearch(es_url, request_timeout=120)
    ollama_client = ollama.Client(host=ollama_host)
    if not es.ping():
        raise ConnectionError(f"Cannot connect to Elasticsearch at {es_url}.")

    documents = load_documents(args.csv)
    texts = [document["embedding_text"] for document in documents]

    print(f"Generating embeddings for {len(documents)} behavioral indicators using '{embedding_model}'...")
    vectors = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        response = ollama_client.embed(model=embedding_model, input=batch)
        batch_vectors = response.get("embeddings", []) if isinstance(response, dict) else response.embeddings
        if len(batch_vectors) != len(batch):
            raise RuntimeError("Ollama returned an unexpected number of embeddings.")
        vectors.extend(batch_vectors)

    dimensions = len(vectors[0]) if vectors else 0
    if dimensions == 0 or any(len(vector) != dimensions for vector in vectors):
        raise RuntimeError("Embedding vectors are empty or have inconsistent dimensions.")

    exists = es.indices.exists(index=index_name)
    if exists and args.recreate:
        es.indices.delete(index=index_name)
        exists = False

    if exists:
        current_mapping = es.indices.get_mapping(index=index_name)[index_name]["mappings"]
        metadata = current_mapping.get("_meta", {})
        current_model = metadata.get("embedding_model")
        current_dimensions = metadata.get("embedding_dimensions")
        if current_model != embedding_model or current_dimensions != dimensions:
            raise RuntimeError(
                f"Index '{index_name}' uses model={current_model}, dimensions={current_dimensions}; "
                f"this run uses model={embedding_model}, dimensions={dimensions}. "
                "Run again with --recreate to rebuild the index."
            )
    else:
        es.indices.create(
            index=index_name,
            mappings={
                "_meta": {
                    "embedding_model": embedding_model,
                    "embedding_dimensions": dimensions,
                    "source_csv": Path(args.csv).name,
                },
                "properties": {
                    "indicator_id": {"type": "keyword"},
                    "competency": {"type": "keyword"},
                    "definition": {"type": "text"},
                    "behavioral_indicator": {"type": "text"},
                    "category": {"type": "keyword"},
                    "source": {"type": "keyword"},
                    "indicator_number": {"type": "integer"},
                    "embedding_text": {"type": "text"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": dimensions,
                        "index": True,
                        "similarity": "cosine",
                    },
                },
            },
        )

    actions = []
    for document, vector in zip(documents, vectors):
        source = {**document, "embedding": vector, "embedding_model": embedding_model}
        actions.append(
            {
                "_op_type": "index",
                "_index": index_name,
                "_id": document["indicator_id"],
                "_source": source,
            }
        )

    success, errors = helpers.bulk(es, actions, refresh=True, raise_on_error=False)
    if errors:
        raise RuntimeError(f"Indexed {success} documents, but some failed: {errors[:3]}")

    count = es.count(index=index_name)["count"]
    print(f"Done. Indexed {success} documents into '{index_name}'. Current document count: {count}.")
    print(f"Embedding model: {embedding_model} ({dimensions} dimensions)")


if __name__ == "__main__":
    main()
