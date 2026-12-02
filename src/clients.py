import ollama
from elasticsearch import Elasticsearch

from src.config import get_elasticsearch_url, get_ollama_host


def create_clients():
    """Create Elasticsearch and Ollama clients."""
    es_client = Elasticsearch(get_elasticsearch_url(), request_timeout=60)
    ollama_client = ollama.Client(host=get_ollama_host())
    return es_client, ollama_client
