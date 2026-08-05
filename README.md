# Research Paper Intelligence Hub

Research Paper Intelligence Hub is a local-first dashboard for tracking fast-moving research areas. It syncs recent papers from arXiv for a configured set of topics, stores them in SQLite, makes the corpus searchable, and generates lightweight intelligence for each paper so you can scan new work faster.

The project is designed for researchers, builders, analysts, and technical teams who want a practical research operating system without needing a paid API key or a hosted database. It is especially useful when you repeatedly monitor areas such as retrieval augmented generation, agentic AI, LLM evaluation, and multimodal learning.

![Dashboard overview](docs/assets/dashboard.jpg)

## What The Project Does

The hub turns a topic list into a continuously refreshed local research library. On startup and on a recurring schedule, it queries the public arXiv Atom API, fetches the latest papers for each topic, normalizes the paper metadata, stores everything locally, and rebuilds a full-text search index.

After papers are stored, the app adds local extractive intelligence:

- Short generated briefs from each title and abstract
- Key claim extraction
- Method and evaluation signals
- Limitation signals
- Important terms
- Related papers based on local corpus similarity
- Topic, category, freshness, and sync analytics

The result is a browser UI where you can move from a high-level research dashboard into a detailed inspection flow for individual papers.

## UI Tour

### Dashboard

The dashboard is the command center for the local corpus. It shows total paper count, number of tracked topics, the most common arXiv category, the latest sync date, fresh papers, topic coverage, and a compact research map.

Use this screen when you want to quickly answer:

- What has recently entered the corpus?
- Which tracked topics have the most coverage?
- Which arXiv categories dominate the current dataset?
- When was the local library last refreshed?

### Library And Paper Detail

The library view is built for paper-by-paper inspection. The left side lists synced papers with topic, category, date, authors, and abstract snippets. Selecting a paper opens a detail panel with the full abstract, arXiv/PDF links, generated brief, key claims, method signals, limitation signals, key terms, and related local papers.

This is the main research workflow:

1. Filter by topic or search across the corpus.
2. Select a promising paper.
3. Read the generated brief and extracted signals.
4. Open the arXiv or PDF link when the paper deserves deeper reading.
5. Use related papers to find nearby work already in the local library.

![Library paper detail view](docs/assets/library-detail.jpg)

### Signals

The signals view summarizes the shape of the synced corpus. It highlights trending terms, category distribution, and recent sync history so you can see where the tracked research stream is clustering.

Use this screen for lightweight research monitoring:

- Spot recurring concepts across abstracts
- See which arXiv categories are most represented
- Confirm whether sync jobs are succeeding
- Identify new terms worth searching in the library

![Signals analytics view](docs/assets/signals.jpg)

## Core Features

- Automatic arXiv sync for configurable research topics
- Manual sync from the browser UI
- SQLite persistence for a durable local corpus
- SQLite FTS5 full-text search over titles, abstracts, authors, categories, and topics
- Paper detail pages with extracted insights
- Related-paper discovery from local text similarity
- Dashboard analytics for freshness, topic coverage, categories, trends, and sync runs
- Local-first operation with no paid API key required
- FastAPI backend with a static browser UI
- Simple test coverage for the insight engine

## How It Works

```mermaid
flowchart LR
  A["Configured topics"] --> B["arXiv Atom API"]
  B --> C["Parser and normalizer"]
  C --> D["SQLite papers table"]
  D --> E["FTS5 search index"]
  D --> F["Insight engine"]
  F --> G["Claims, methods, limitations, terms"]
  D --> H["Analytics API"]
  E --> I["Search API"]
  G --> J["Paper detail API"]
  H --> K["Browser dashboard"]
  I --> K
  J --> K
```

The backend starts in `app/main.py`. It creates the FastAPI app, mounts the static UI, initializes the database, and starts the background sync service during the app lifespan.

The sync service in `app/services/scheduler.py` coordinates periodic and manual syncs. It records each run in SQLite, asks the arXiv client for recent papers for every configured topic, and upserts the results.

The database layer in `app/db.py` owns schema creation, FTS indexing, paper queries, related-paper lookup, analytics, and sync-run history.

The insight engine in `app/services/insight_engine.py` performs local extractive analysis from titles and abstracts. It does not call an external LLM, which keeps the app cheap and easy to run offline after data has been synced.

The frontend in `app/static` is a single-page browser app. It calls the local API endpoints, renders the dashboard, handles search and topic filters, and displays the paper detail inspector.

## Project Structure

```text
research-intelligence-hub/
  app/
    main.py                FastAPI app, static mounting, API routes
    config.py              Runtime settings loaded from environment variables
    db.py                  SQLite schema, FTS5 index, paper queries, analytics
    services/
      arxiv_client.py      arXiv Atom API client and feed parser
      insight_engine.py    Local extractive paper intelligence
      scheduler.py         Background and manual sync orchestration
      text_utils.py        Tokenization, ranking, and similarity helpers
    static/
      index.html           Browser app shell
      styles.css           UI styling
      app.js               Frontend state, rendering, and API calls
  data/
    research_hub.db        Local SQLite database created at runtime
  docs/
    assets/                README screenshots
  scripts/
    sync_once.py           CLI helper for one manual sync
  tests/
    test_insight_engine.py Core insight and similarity tests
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

On startup, the app creates `data/research_hub.db` if it does not already exist and begins syncing papers for the topics configured in `.env`.

## Configuration

Edit `.env` to control the research stream:

```bash
RIH_TOPICS="retrieval augmented generation,agentic AI,LLM evaluation,multimodal learning"
RIH_MAX_RESULTS_PER_TOPIC=25
RIH_SYNC_INTERVAL_MINUTES=360
RIH_DATABASE_PATH="data/research_hub.db"
RIH_ARXIV_DELAY_SECONDS=3
```

Settings:

- `RIH_TOPICS`: comma-separated research topics to query on arXiv
- `RIH_MAX_RESULTS_PER_TOPIC`: maximum papers fetched per topic per sync
- `RIH_SYNC_INTERVAL_MINUTES`: delay between background syncs
- `RIH_DATABASE_PATH`: SQLite database location
- `RIH_ARXIV_DELAY_SECONDS`: polite delay after arXiv requests

The sync uses arXiv's public Atom API and sorts by latest update date. Keep the interval and result count reasonable so the app remains a good API citizen.

## API Reference

```text
GET  /api/health
GET  /api/config
POST /api/sync
GET  /api/papers?q=&topic=&limit=50
GET  /api/papers/{paper_id}
GET  /api/papers/{paper_id}/related
GET  /api/analytics
```

Important responses:

- `/api/config` returns active topics and sync settings.
- `/api/papers` returns searchable paper cards for the library.
- `/api/papers/{paper_id}` returns full paper metadata and generated insights.
- `/api/papers/{paper_id}/related` returns similar papers from the local corpus.
- `/api/analytics` powers dashboard metrics, topic bars, category bars, trending terms, latest papers, and sync history.

## Manual Sync

Run a one-off sync without opening the browser:

```bash
python scripts/sync_once.py
```

You can also trigger the same workflow from the "Sync latest" button in the sidebar.

## Tests

```bash
pytest
```

The current tests cover claim/method/limitation extraction and similarity ranking behavior.

## Design Notes

This project intentionally favors simple local infrastructure:

- SQLite keeps setup small and makes the corpus portable.
- FTS5 provides useful search without running a separate search service.
- Local extractive insights keep the app free of provider lock-in.
- FastAPI keeps the API easy to inspect, extend, and test.
- The static frontend keeps deployment and local development straightforward.

The app is a good base for adding heavier research intelligence later, such as embeddings, PDF parsing, Zotero export, weekly digests, or optional LLM-generated summaries.

## Suggested GitHub Description

> Local research intelligence hub that automatically syncs the latest arXiv papers, indexes them in SQLite FTS, and generates paper-level insights, trends, and related-work maps through a FastAPI dashboard.

## Roadmap Ideas

- Add PDF text extraction and section-aware summaries
- Add vector embeddings with a local model
- Add export to Zotero, BibTeX, or Markdown reading lists
- Add saved searches and watchlists
- Add weekly digest emails
- Add optional LLM/provider abstraction for richer summaries
- Add Docker packaging for one-command local startup
