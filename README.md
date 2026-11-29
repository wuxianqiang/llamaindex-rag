# Kuaishou RAG

Python + LlamaIndex + Milvus RAG project. Phase 1 implements a static-site (SSG) documentation crawler for the Kuaishou `ks.canIUse` page.

## Phase 1 scope

- Fetch the pre-rendered HTML with `requests` only.
- Parse and clean HTML with BeautifulSoup + lxml.
- Preserve headings, paragraphs, tables, lists, and code examples.
- Save raw HTML and normalized JSON with a SHA-256 content hash.
- No Playwright, browser automation, Milvus, embeddings, or LLM calls in this phase.

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

## Output

- `data/raw/ks.canIUse.html`
- `data/processed/ks.canIUse.json`

If the extracted content is unexpectedly short, inspect the saved HTML and update the content selectors in `crawler/parser.py`. Respect the source website's terms and reasonable request rates.
