# Research Paper Intelligence Hub

A project for discovering, syncing, searching, and analyzing the latest research papers from arXiv.

The app runs locally with FastAPI, SQLite, and a polished browser UI. It automatically syncs recent papers for configured research topics, stores them locally, builds a searchable index, and generates lightweight paper intelligence such as key claims, method signals, limitation signals, and related-paper links.

## Features

- Automatic arXiv sync for configurable research topics
- Manual sync from the UI
- SQLite persistence with FTS5 full-text search
- Freshness, relevance, and citation-style source metadata
- Paper detail view with:
  - Abstract
  - Authors
  - Categories
  - Links to arXiv and PDF
  - Key claim extraction
  - Method and limitation signals
  - Related papers from local corpus similarity
- Dashboard analytics:
  - Papers by topic
  - Category distribution
  - Recent sync status
  - Trending terms
- Local-first: no paid API key required

## Architecture

```text
research-intelligence-hub/
  app/
    main.py                FastAPI app and API routes
    config.py              Runtime settings
    db.py                  SQLite schema and queries
    services/
      arxiv_client.py      arXiv Atom API client
      insight_engine.py    Local extractive intelligence
      scheduler.py         Background sync loop
      text_utils.py        Tokenization and ranking helpers
    static/
      index.html           Browser app
      styles.css           Portfolio-grade UI
      app.js               Frontend behavior
  scripts/
    sync_once.py           CLI sync helper
  tests/
    test_insight_engine.py Core analysis tests
```

## Quick Start

```bash
cd research-intelligence-hub
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

On startup, the app creates `data/research_hub.db` and begins syncing papers for the topics in `.env`.

## Configuration

Edit `.env`:

```bash
RIH_TOPICS="retrieval augmented generation,agentic AI,LLM evaluation,multimodal learning"
RIH_MAX_RESULTS_PER_TOPIC=25
RIH_SYNC_INTERVAL_MINUTES=360
RIH_DATABASE_PATH="data/research_hub.db"
```

The sync uses arXiv's public Atom API and sorts by latest update date. Keep the interval reasonable so you are a good API citizen.

## API

```text
GET  /api/health
GET  /api/config
POST /api/sync
GET  /api/papers?q=&topic=&limit=50
GET  /api/papers/{paper_id}
GET  /api/papers/{paper_id}/related
GET  /api/analytics
```

## Manual Sync

```bash
python scripts/sync_once.py
```

## Tests

```bash
pytest
```

## Suggested GitHub Description

> Local research intelligence hub that automatically syncs the latest arXiv papers, indexes them in SQLite FTS, and generates paper-level insights, trends, and related-work maps through a FastAPI dashboard.

## Roadmap Ideas

- Add PDF text extraction and section-aware summaries
- Add vector embeddings with a local model
- Add Zotero export
- Add weekly digest emails
- Add model/provider abstraction for optional LLM summaries
