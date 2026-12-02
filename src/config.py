import os

from dotenv import load_dotenv

load_dotenv()


def get_elasticsearch_url() -> str:
    return os.getenv("ELASTICSEARCH_URL", "http://localhost:9200").strip()


def get_index_name() -> str:
    return os.getenv("ELASTICSEARCH_INDEX", "campus-competency-kbi").strip()


def get_ollama_host() -> str:
    return os.getenv("OLLAMA_HOST", "http://localhost:11434").strip()


def get_chat_model() -> str:
    model = os.getenv("OLLAMA_CHAT_MODEL", "qwen3.5:0.8b").strip()
    if not model:
        raise ValueError("Set OLLAMA_CHAT_MODEL in your .env file.")
    return model


def get_embedding_model() -> str:
    model = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b").strip()
    if not model:
        raise ValueError("Set OLLAMA_EMBED_MODEL in your .env file.")
    return model


def get_top_k() -> int:
    value = int(os.getenv("TOP_K", "5"))
    if value < 1:
        raise ValueError("TOP_K must be at least 1.")
    return value
