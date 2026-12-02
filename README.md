# Competency Evidence Extractor

A local Streamlit application that retrieves behavioral indicators for one selected competency and extracts supporting passages from an interview transcript using Ollama and Elasticsearch.

Check out the static prototype:
[https://evidence-extractor.streamlit.app/](https://evidence-extractor.streamlit.app/)

## Overview

For each submission, the app:

1. Loads competency options from the pre-indexed Elasticsearch knowledge base.
2. Accepts one competency selection and one interview transcript (`Text`).
3. Generates a transcript embedding with the configured Ollama embedding model.
4. Retrieves behavioral indicators filtered to the selected competency.
5. Uses a local Ollama chat model to extract at most one verbatim evidence passage per retrieved indicator.
6. Displays the indicators, extracted evidence, retrieval scores, and evidence coverage. A UUID `TEXT_ID` is generated automatically.

The local indexing input is `data/syracuse_campus_org_competencies.csv` (five competencies and 25 behavioral indicators selected from the [Syracuse University Competency Library](https://performance.syr.edu/competency-library/)). The CSV is intentionally excluded from version control because it contains verbatim source text and the source page does not state an explicit redistribution license. Keep your local copy for indexing, and obtain permission or use a dataset you are authorized to redistribute before adding source text to a public repository.

## Requirements

- Python **3.12 recommended**. The code uses Python 3.10+ type-annotation syntax, so Python 3.9 is not supported.
- Docker Desktop or Docker Engine with Docker Compose
- [Ollama](https://ollama.com/download)
- Chat model: `qwen3.5:0.8b`
- Embedding model: `qwen3-embedding:0.6b`

Install and download the models:

```bash
ollama pull qwen3.5:0.8b
ollama pull qwen3-embedding:0.6b
ollama list
```

Keep the Ollama application or service running while using the app. The chat and embedding models serve different purposes. Use the same embedding model for indexing the CSV and embedding transcript queries.

## Setup

Run the commands from the project root directory.

### 1. Start Elasticsearch

```bash
docker compose up -d elasticsearch
curl http://localhost:9200
```

The Compose configuration runs a single-node Elasticsearch instance for local development. It disables Elasticsearch security and binds port `9200` to localhost. Do not expose this instance to a public network.

### 2. Configure environment variables

Create the local environment file:

```bash
cp .env.example .env
```

The defaults use Ollama at `http://localhost:11434` and the two model names listed above. Change `.env` if your Ollama host, model names, or Elasticsearch settings differ.

### 3. Create the Python 3.12 virtual environment

Use Python 3.12 to create `.venv`. Do not create this environment with Python 3.9, Anaconda's base interpreter, or an unverified `python3` command.

**macOS**

Check that Python 3.12 is installed:

```bash
python3.12 --version
```

If the command is not found and you use Homebrew, install Python 3.12:

```bash
brew install python@3.12
```

Create and activate the environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 4. Install and verify Python dependencies

With `.venv` activated, run:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Verify that the active interpreter and Ollama Python package are inside this project's `.venv`:

**macOS / Linux**

```bash
which python
python -c "import sys, ollama; print(sys.version); print(sys.executable); print(ollama.__file__)"
```

**Windows PowerShell**

```powershell
python -c "import sys, ollama; print(sys.version); print(sys.executable); print(ollama.__file__)"
```

The printed executable and package paths should point to this project's `.venv` directory. The `ollama` Python package is installed by `requirements.txt`; it is separate from the Ollama application that runs the local models.

### 5. Index the knowledge base

Make sure Elasticsearch and Ollama are running, then execute:

```bash
python index_knowledge_base.py
```

The script expects `data/syracuse_campus_org_competencies.csv` to exist locally. Add your authorized CSV at that path, then the script creates embeddings with the configured Ollama embedding model and indexes the behavioral indicators in Elasticsearch. Run this once for the initial setup. The CSV is not included in the Git repository by default; `.gitignore` keeps it local.

To delete and rebuild the index, for example after changing the embedding model, run:

Sample source data: [https://performance.syr.edu/competency-library](https://performance.syr.edu/competency-library)

```bash
python index_knowledge_base.py --recreate
```

The Streamlit app uses the existing index. It does not re-index the CSV when the app starts or when a transcript is submitted.

### 6. Run the Streamlit app

Keep `.venv` activated and start Streamlit through the active Python interpreter:

```bash
python -m streamlit run app.py
```

On macOS, this direct command also works if you prefer not to rely on shell activation:

```bash
.venv/bin/python -m streamlit run app.py
```

Select one competency from the dropdown, paste the interview transcript into `Text`, and select **Extract evidence**. The competency options are loaded from Elasticsearch.

When opening a new terminal, activate the existing environment again before running the app:

```bash
cd path/to/competency-evidence-extractor-v2
source .venv/bin/activate
python -m streamlit run app.py
```

## Troubleshooting

### `TypeError: unsupported operand type(s) for |: 'type' and 'NoneType'`

The project was launched with Python 3.9. The source uses the `X | None` type-annotation syntax, which requires Python 3.10 or later. Recreate `.venv` with Python 3.12:

```bash
deactivate  # if a virtual environment is currently active
rm -rf .venv
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### `ModuleNotFoundError: No module named 'ollama'`

The app is likely running under a different Python environment, such as global Python or Anaconda, or the dependencies were installed outside `.venv`. Activate the project environment and install the requirements again:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

To confirm which Python will run the app:

```bash
which python
python -c "import sys; print(sys.executable)"
```

Both should point inside this project's `.venv`. Prefer `python -m streamlit run app.py` over `streamlit run app.py` so Streamlit is launched by the active interpreter.

### Elasticsearch or Ollama connection errors

- Check Elasticsearch with `curl http://localhost:9200`.
- Check that the Ollama application or service is running.
- Check installed Ollama models with `ollama list`.
- Confirm `ELASTICSEARCH_URL` and `OLLAMA_HOST` in `.env`.
- Confirm that the knowledge base has been indexed before opening the app.

## Project structure

```text
competency-evidence-extractor-v2/
├── app.py
├── index_knowledge_base.py
├── data/
│   ├── .gitkeep
│   └── syracuse_campus_org_competencies.csv  # local input; not committed
├── src/
│   ├── clients.py
│   ├── config.py
│   ├── extraction.py
│   ├── knowledge_base.py
│   ├── pipeline.py
│   └── retrieval.py
├── .env.example
├── docker-compose.yml
├── requirements.txt
└── README.md
```

| Module | Responsibility |
|---|---|
| `app.py` | Streamlit interface and generated `TEXT_ID` |
| `src/clients.py` | Elasticsearch and Ollama clients |
| `src/config.py` | Environment and model settings |
| `src/knowledge_base.py` | Index validation and competency options |
| `src/retrieval.py` | Transcript embeddings and competency-filtered kNN search |
| `src/extraction.py` | Extraction prompt and structured Ollama response |
| `src/pipeline.py` | Retrieval and extraction orchestration |
| `index_knowledge_base.py` | CSV embedding and Elasticsearch indexing |

## Retrieval and output notes

- Each submission processes one selected competency.
- Elasticsearch kNN search filters results by the selected `competency` field.
- `TOP_K` defaults to `5`, matching the five indicators currently provided for each competency.
- The chat model is instructed to return at most one verbatim evidence passage per retrieved indicator and an empty string when no supporting passage is found.
- `RETRIEVAL_SCORE` is the Elasticsearch vector-search score; it is not an evidence-quality score.
- `COVERAGE_PERCENTAGE` is the proportion of retrieved indicators with a non-empty extracted passage; it is not a competency rating.
- Check every extracted passage against the original transcript. The model output is a prototype aid, not a validated assessment result.

## Elasticsearch

The project uses self-managed Elasticsearch with Ollama-generated embeddings and Elasticsearch kNN search.
