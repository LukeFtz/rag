# RAG Assistant (`main` branch)

A chat assistant that answers questions from web pages you give it, using Retrieval-Augmented Generation (RAG). The prompts are set up for plastic recycling and building recycling machines, and answers are in Brazilian Portuguese (`pt-BR`).

## Branches

| | `main` (this branch) | `chaining` |
|---|---|---|
| Focus | RAG | RAG orchestrated with LangGraph, traced with LangSmith |
| Flow | Plain Python classes called in sequence | Two LangGraph graphs: `agent` (questions) and `ingestion` (loading URLs) |
| LLM call | `ChatOpenRouter` in a LangChain prompt chain | OpenAI client pointed at OpenRouter, wrapped with LangSmith's `wrap_openai` |
| Page loading | `requests`, one URL at a time, tries `.data` endpoints first | `aiohttp`, with URL validation and a list of failed sources |
| Errors while loading | The error is shown in the chat | Conditional edges lead to a success or failure message |
| Observability | Console output | LangSmith traces and LangGraph Studio |

Both branches use Neo4j as the vector store, Hugging Face embeddings, OpenRouter for the language model, Playwright for JavaScript-rendered pages, and Flask for the web page.

## How it works

- **Loading:** fetch the page, extract its text, split it into chunks of 1000 characters with 200 of overlap, create embeddings and save them in Neo4j.
- **Asking:** find the 10 most similar chunks, keep those with a score above 0.5, and send them with your question to the model.

The main code is in `services/search.py` (loading) and `services/answer.py` (answering).

## Requirements

- Python 3.12
- Docker with Docker Compose
- An [OpenRouter](https://openrouter.ai) API key

The dependencies include PyTorch with CUDA packages, so the first install downloads several gigabytes.

## Setup

**1. Get the branch**

```bash
git checkout main
```

**2. Create a virtual environment and install the dependencies**

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

**3. Install the browser Playwright uses**

```bash
.venv/bin/playwright install --with-deps chromium
```

**4. Create a `.env` file** in the project root with these variables:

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

`.env.example` on this branch does not list all of them, so use this table.

**5. Start Neo4j**

```bash
docker compose up -d
```

The Neo4j browser is at <http://localhost:7474>.

## Run

```bash
.venv/bin/python main.py
```

Open <http://localhost:5000>. Each message must start with one of two prefixes:

| Message | What it does |
|---|---|
| `resources: https://example.com/page1;https://example.com/page2` | Loads the pages. Separate URLs with `;` |
| `question: How do I build a shredder?` | Answers from the loaded pages |

Load at least one page before asking questions.

## Known limitations

- A URL that fails to load is still listed as loaded. Check the console for errors.
- The web page sends each reply from the pipeline to the model a second time (`ask()` in `routes/routes.py`), which adds cost and can change the answer.
- Loading the same URL twice stores its text twice.
- `main.py` starts Flask in debug mode on all network interfaces. Use it for local development only.
