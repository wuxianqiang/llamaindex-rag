# Kuaishou RAG

Python + LlamaIndex + DashScope Embedding + Milvus RAG project. The current pipeline ingests a static-site (SSG) Kuaishou API documentation page.

## Ingestion architecture

1. **Fetch HTML** over HTTP with an encoding-aware LlamaIndex-compatible reader.
2. **Parse HTML** with BeautifulSoup + lxml, preserving headings, paragraphs, tables, lists, and code examples.
3. **Split into sections** using the project's heading-based rules.
4. **Normalize documents** and calculate a SHA-256 content hash.
5. **Create section-level LlamaIndex Documents**. Each section carries source URL, page ID, heading, and section index metadata.
6. **Generate embeddings** with Alibaba Cloud Model Studio (DashScope) `text-embedding-v2`.
7. **Store vectors and text** in Milvus through LlamaIndex's `MilvusVectorStore`.

The pipeline uses HTTP fetching only. It does not use Playwright or browser automation.

## Requirements

- Python 3.11
- A running Milvus server reachable at `http://localhost:19530`
- An Alibaba Cloud Model Studio / DashScope API key

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set your DashScope API key:

```dotenv
DASHSCOPE_API_KEY=your-real-api-key
DASHSCOPE_EMBEDDING_MODEL=text-embedding-v2
MILVUS_URI=http://localhost:19530
MILVUS_COLLECTION=ks_api_docs
MILVUS_DIM=1536
```

Do not commit `.env` or expose the API key.

Run the full ingestion pipeline:

```bash
python main.py
```

The command fetches and parses the page, writes local JSON artifacts, calls DashScope to embed each section, and inserts the vectors and text into the configured Milvus collection.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `TARGET_URL` | Kuaishou `ks.canIUse` page | SSG page to ingest |
| `DASHSCOPE_API_KEY` | empty | DashScope API key; required for indexing |
| `DASHSCOPE_EMBEDDING_MODEL` | `text-embedding-v2` | DashScope text embedding model |
| `MILVUS_URI` | `http://localhost:19530` | Milvus server URI |
| `MILVUS_COLLECTION` | `ks_api_docs` | Collection name |
| `MILVUS_DIM` | `1536` | Embedding vector dimension; must match the model |

The default `text-embedding-v2` model returns 1536-dimensional vectors. If you change the embedding model, ensure `MILVUS_DIM` matches the actual output dimension. A collection created with one vector dimension cannot accept vectors with a different dimension.

## Re-ingestion behavior

Each parsed section is converted to a LlamaIndex Document with a stable ID based on the source page ID and section index. Before inserting a section again, the pipeline asks Milvus to delete vectors associated with that section document ID. This prevents repeated runs from leaving old copies of the same section in the collection.

The collection is not dropped on each run (`overwrite=False`).

## Output

- `data/raw/ks.canIUse.html`: fetched HTML.
- `data/processed/ks.canIUse.json`: normalized project document and parsed sections.
- `data/processed/ks.canIUse.llama.json`: complete LlamaIndex Document representation.
- Milvus collection `ks_api_docs`: section text, metadata, and DashScope embeddings.

## Dependencies

- `llama-index-core`
- `llama-index-readers-web`
- `llama-index-embeddings-dashscope`
- `llama-index-vector-stores-milvus`
- `pymilvus`
- `beautifulsoup4` + `lxml`
- `requests`
- `python-dotenv`
- `html2text`

## Design notes

- The reader decodes response bytes using HTML encoding detection to avoid Chinese text corruption when the server's charset is missing or incorrect.
- HTML is retained until BeautifulSoup parsing so API tables and code blocks are not lost during text conversion.
- The normalized JSON remains the auditable source format; section-level LlamaIndex Documents are the indexing input.
- Milvus stores both the text and its vector through the LlamaIndex vector-store integration.

Respect the source website's terms and reasonable request rates.
