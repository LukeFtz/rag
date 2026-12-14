# RAG Assistant: LangChain, LangGraph and LangSmith (`chaining` branch)

A chat assistant that answers questions from web pages you give it, using Retrieval-Augmented Generation (RAG). The prompts are set up for plastic recycling and building recycling machines, and answers are in Brazilian Portuguese (`pt-BR`).

## Branches

| | `main` | `chaining` (this branch) |
|---|---|---|
| Focus | RAG | RAG orchestrated with LangGraph, traced with LangSmith |
| Flow | Plain Python classes called in sequence | Two LangGraph graphs: `agent` (questions) and `ingestion` (loading URLs) |
| LLM call | `ChatOpenRouter` in a LangChain prompt chain | OpenAI client pointed at OpenRouter, wrapped with LangSmith's `wrap_openai` |
| Page loading | `requests`, one URL at a time, tries `.data` endpoints first | `aiohttp`, with URL validation and a list of failed sources |
| Errors while loading | The error is shown in the chat | Conditional edges lead to a success or failure message |
| Observability | Console output | LangSmith traces and LangGraph Studio |

Both branches use Neo4j as the vector store, Hugging Face embeddings, OpenRouter for the language model, Playwright for JavaScript-rendered pages, and Flask for the web page.

## How it works

**`agent` graph**

```
START → retrive_vector_search_results → generate_nlp_response → END
```

**`ingestion` graph**

```
START → get_sources → load_and_split ─┬─ pages loaded ─→ create_and_store_embeddings ─┬─ saved ─→ success_nlp_message ─┬─→ END
                                      │                                               │                                └─ some sources failed ─┐
                                      └─ nothing loaded ──────────────────────────────┴─ nothing saved ─→ failed_nlp_message ←────────────────┘
                                                                                                               └─→ END
```

The graphs are defined in `services/graph.py` and their nodes in `services/deeps.py`.

## Requirements

- Python 3.12
- Docker with Docker Compose
- An [OpenRouter](https://openrouter.ai) API key
- A [LangSmith](https://smith.langchain.com) API key (for tracing and Studio)

The dependencies include PyTorch with CUDA packages, so the first install downloads several gigabytes.

## Setup

**1. Get the branch**

```bash
git checkout chaining
```

**2. Create a virtual environment and install the dependencies**

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt aiohttp==3.14.5
```

`aiohttp` is named separately because the code uses it but `requirements.txt` does not list it.

**3. Install the browser Playwright uses**

```bash
.venv/bin/playwright install --with-deps chromium
```

**4. Create your `.env` file**

```bash
cp .env.example .env
```

Fill it in:

| Variable | Description | Example |
|---|---|---|
| `NEO4J_HOST` | Neo4j connection URL | `bolt://localhost:7687` |
| `NEO4J_USER` | Neo4j user. The Docker image requires `neo4j` | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j password, at least 8 characters | |
| `OPENROUTER_API` | OpenRouter chat completions URL | `https://openrouter.ai/api/v1/chat/completions` |
| `OPENROUTER_KEY` | Your OpenRouter API key | |
| `OPENROUTER_SITE_URL` | Your site URL, used by OpenRouter for attribution | `http://localhost:5000` |
| `OPENROUTER_SITE_NAME` | Your app name, used by OpenRouter for attribution | `RAG Assistant` |
| `NLP_MODEL` | OpenRouter model ID | `dots-studio/dots-3-note-preview:free` |
| `EMBEDDING_MODEL` | Hugging Face embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| `SECRET_KEY` | Any random string, signs the Flask session | |
| `LANGSMITH_API_KEY` | Your LangSmith API key | |
| `LANGSMITH_TRACING` | Turns tracing on or off | `true` |
| `LANGSMITH_ENDPOINT` | LangSmith API URL | `https://api.smith.langchain.com` |
| `LANGSMITH_PROJECT` | Project the traces are saved in | `rag` |

With tracing on, your questions, the retrieved text and the model's answers are sent to LangSmith.

**5. Start Neo4j**

```bash
docker compose up -d
```

The Neo4j browser is at <http://localhost:7474>.

## Run

### LangGraph Studio (needed to load URLs)

```bash
.venv/bin/langgraph dev
```

This starts a local API server at <http://127.0.0.1:2024> and opens LangGraph Studio. Choose a graph and send a message:

- `ingestion`: one or more URLs, separated by spaces, commas or semicolons
- `agent`: your question

Load at least one page before asking questions.

### Web chat

```bash
.venv/bin/python main.py
```

Open <http://localhost:5000> and type a question. The `question:` prefix is optional.

## Known limitations

- **Loading URLs from the web chat fails.** `resources:` calls the ingestion graph with `invoke`, but the `load_and_split` node is async, so it raises `No synchronous function provided to "load_and_split"`. Use LangGraph Studio to load pages.
- The web chat does not keep conversation memory between messages: a new in-memory checkpointer is created for each request.
- The web page sends each reply from the pipeline to the model a second time (`ask()` in `routes/routes.py`), which adds cost and can change the answer.
- Loading the same URL twice stores its text twice.
- `main.py` starts Flask in debug mode on all network interfaces. Use it for local development only.
