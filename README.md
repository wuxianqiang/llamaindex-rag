# Kuaishou RAG

Python + LlamaIndex + Milvus RAG project. The current phase implements a static-site (SSG) documentation ingestion pipeline for the Kuaishou `ks.canIUse` page.

## Current ingestion architecture

1. **Read HTML** with an encoding-aware reader that follows the LlamaIndex `SimpleWebPageReader` interface. It detects HTML encoding from the response bytes and HTML declarations before creating a LlamaIndex `Document`.
2. **Parse structure** with BeautifulSoup + lxml, preserving heading levels, paragraphs, tables, lists, and code examples.
3. **Normalize metadata** and calculate a SHA-256 content hash.
4. **Convert to LlamaIndex Document** for later node parsing, embedding, and indexing.
5. **Persist both representations** as JSON for inspection and reproducibility.

The pipeline uses HTTP fetching only. It does not use Playwright or browser automation.

## Setup

Python 3.11 is recommended.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

## Dependencies

- `llama-index-core`
- `llama-index-readers-web`
- `html2text` (required by the reader package initialization)
- `beautifulsoup4` + `lxml` (including `UnicodeDammit` for HTML charset detection)
- `requests`

## Output

- `data/raw/ks.canIUse.html`: decoded original HTML returned by the reader.
- `data/processed/ks.canIUse.json`: normalized project document with sections and source metadata.
- `data/processed/ks.canIUse.llama.json`: serialized LlamaIndex `Document`.

## Design notes

- The upstream `SimpleWebPageReader` uses `requests.Response.text` directly. A server's incorrect or missing charset can therefore corrupt Chinese text before downstream parsing. Our reader-compatible subclass decodes response bytes with BeautifulSoup's `UnicodeDammit`, with Requests' detected encoding as a fallback.
- `html_to_text=False` is important: converting HTML to plain text before parsing would discard DOM details needed to preserve API tables and code blocks.
- The normalized JSON remains the project's auditable source format; the LlamaIndex `Document` is the handoff format for downstream LlamaIndex components.
- No Milvus, embeddings, or LLM calls are enabled in this ingestion phase.

Respect the source website's terms and reasonable request rates.
