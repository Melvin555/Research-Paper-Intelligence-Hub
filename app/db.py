from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.services.arxiv_client import ArxivPaper
from app.services.insight_engine import build_paper_insights
from app.services.text_utils import cosine_similarity, top_terms


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS papers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    arxiv_id TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    abstract TEXT NOT NULL,
                    authors_json TEXT NOT NULL,
                    categories_json TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    published_at TEXT,
                    updated_at TEXT,
                    arxiv_url TEXT,
                    pdf_url TEXT,
                    insights_json TEXT NOT NULL,
                    synced_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sync_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    status TEXT NOT NULL,
                    message TEXT,
                    inserted_count INTEGER NOT NULL DEFAULT 0,
                    updated_count INTEGER NOT NULL DEFAULT 0
                );

                UPDATE sync_runs
                SET status = 'interrupted',
                    finished_at = COALESCE(finished_at, started_at),
                    message = COALESCE(message, 'Sync was interrupted before completion')
                WHERE status = 'running';

                DROP TABLE IF EXISTS papers_fts;

                CREATE VIRTUAL TABLE papers_fts USING fts5(
                    title,
                    abstract,
                    authors,
                    categories,
                    topic
                );
                """
            )
            rows = connection.execute("SELECT * FROM papers").fetchall()
            for row in rows:
                connection.execute(
                    """
                    INSERT INTO papers_fts(rowid, title, abstract, authors, categories, topic)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["id"],
                        row["title"],
                        row["abstract"],
                        " ".join(json.loads(row["authors_json"])),
                        " ".join(json.loads(row["categories_json"])),
                        row["topic"],
                    ),
                )

    def create_sync_run(self) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO sync_runs (started_at, status) VALUES (?, ?)",
                (utc_now(), "running"),
            )
            return int(cursor.lastrowid)

    def finish_sync_run(
        self,
        run_id: int,
        status: str,
        message: str,
        inserted_count: int,
        updated_count: int,
    ) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE sync_runs
                SET finished_at = ?, status = ?, message = ?, inserted_count = ?, updated_count = ?
                WHERE id = ?
                """,
                (utc_now(), status, message, inserted_count, updated_count, run_id),
            )

    def upsert_paper(self, paper: ArxivPaper) -> str:
        insights = build_paper_insights(paper.title, paper.abstract)
        payload = (
            paper.arxiv_id,
            paper.title,
            paper.abstract,
            json.dumps(paper.authors),
            json.dumps(paper.categories),
            paper.topic,
            paper.published_at,
            paper.updated_at,
            paper.arxiv_url,
            paper.pdf_url,
            json.dumps(insights),
            utc_now(),
        )

        with self.connect() as connection:
            existing = connection.execute(
                "SELECT id, updated_at FROM papers WHERE arxiv_id = ?", (paper.arxiv_id,)
            ).fetchone()
            if existing:
                connection.execute(
                    """
                    UPDATE papers
                    SET title = ?, abstract = ?, authors_json = ?, categories_json = ?,
                        topic = ?, published_at = ?, updated_at = ?, arxiv_url = ?,
                        pdf_url = ?, insights_json = ?, synced_at = ?
                    WHERE arxiv_id = ?
                    """,
                    (
                        paper.title,
                        paper.abstract,
                        json.dumps(paper.authors),
                        json.dumps(paper.categories),
                        paper.topic,
                        paper.published_at,
                        paper.updated_at,
                        paper.arxiv_url,
                        paper.pdf_url,
                        json.dumps(insights),
                        utc_now(),
                        paper.arxiv_id,
                    ),
                )
                row_id = int(existing["id"])
                connection.execute("DELETE FROM papers_fts WHERE rowid = ?", (row_id,))
                self._insert_fts(connection, row_id, paper)
                return "updated"

            cursor = connection.execute(
                """
                INSERT INTO papers (
                    arxiv_id, title, abstract, authors_json, categories_json, topic,
                    published_at, updated_at, arxiv_url, pdf_url, insights_json, synced_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                payload,
            )
            row_id = int(cursor.lastrowid)
            self._insert_fts(connection, row_id, paper)
            return "inserted"

    def _insert_fts(self, connection: sqlite3.Connection, row_id: int, paper: ArxivPaper) -> None:
        connection.execute(
            """
            INSERT INTO papers_fts(rowid, title, abstract, authors, categories, topic)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                row_id,
                paper.title,
                paper.abstract,
                " ".join(paper.authors),
                " ".join(paper.categories),
                paper.topic,
            ),
        )

    def list_papers(self, q: str = "", topic: str = "", limit: int = 50) -> list[dict]:
        with self.connect() as connection:
            if q:
                rows = connection.execute(
                    """
                    SELECT papers.*, bm25(papers_fts) AS rank
                    FROM papers_fts
                    JOIN papers ON papers_fts.rowid = papers.id
                    WHERE papers_fts MATCH ?
                    AND (? = '' OR papers.topic = ?)
                    ORDER BY rank, datetime(papers.updated_at) DESC
                    LIMIT ?
                    """,
                    (escape_fts_query(q), topic, topic, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT * FROM papers
                    WHERE (? = '' OR topic = ?)
                    ORDER BY datetime(updated_at) DESC
                    LIMIT ?
                    """,
                    (topic, topic, limit),
                ).fetchall()
        return [paper_row_to_dict(row) for row in rows]

    def get_paper(self, paper_id: int) -> dict | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
        return paper_row_to_dict(row) if row else None

    def related_papers(self, paper_id: int, limit: int = 6) -> list[dict]:
        paper = self.get_paper(paper_id)
        if not paper:
            return []
        target_text = f"{paper['title']} {paper['abstract']}"
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM papers WHERE id != ? ORDER BY datetime(updated_at) DESC LIMIT 250",
                (paper_id,),
            ).fetchall()

        scored = []
        for row in rows:
            candidate = paper_row_to_dict(row)
            score = cosine_similarity(target_text, f"{candidate['title']} {candidate['abstract']}")
            if score > 0:
                candidate["similarity"] = round(score, 3)
                scored.append(candidate)
        scored.sort(key=lambda item: item["similarity"], reverse=True)
        return scored[:limit]

    def analytics(self) -> dict:
        with self.connect() as connection:
            total = connection.execute("SELECT COUNT(*) AS count FROM papers").fetchone()["count"]
            by_topic = [
                dict(row)
                for row in connection.execute(
                    "SELECT topic, COUNT(*) AS count FROM papers GROUP BY topic ORDER BY count DESC"
                ).fetchall()
            ]
            latest = [
                paper_row_to_dict(row)
                for row in connection.execute(
                    "SELECT * FROM papers ORDER BY datetime(updated_at) DESC LIMIT 5"
                ).fetchall()
            ]
            sync_runs = [
                dict(row)
                for row in connection.execute(
                    "SELECT * FROM sync_runs ORDER BY id DESC LIMIT 5"
                ).fetchall()
            ]
            rows = connection.execute(
                "SELECT abstract, title, categories_json FROM papers ORDER BY datetime(updated_at) DESC LIMIT 300"
            ).fetchall()

        category_counts: dict[str, int] = {}
        texts = []
        for row in rows:
            texts.append(f"{row['title']} {row['abstract']}")
            for category in json.loads(row["categories_json"]):
                category_counts[category] = category_counts.get(category, 0) + 1

        categories = [
            {"category": category, "count": count}
            for category, count in sorted(category_counts.items(), key=lambda item: item[1], reverse=True)[:12]
        ]
        return {
            "total_papers": total,
            "by_topic": by_topic,
            "categories": categories,
            "trending_terms": top_terms(texts, limit=16),
            "latest_papers": latest,
            "sync_runs": sync_runs,
        }


def paper_row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "arxiv_id": row["arxiv_id"],
        "title": row["title"],
        "abstract": row["abstract"],
        "authors": json.loads(row["authors_json"]),
        "categories": json.loads(row["categories_json"]),
        "topic": row["topic"],
        "published_at": row["published_at"],
        "updated_at": row["updated_at"],
        "arxiv_url": row["arxiv_url"],
        "pdf_url": row["pdf_url"],
        "insights": json.loads(row["insights_json"]),
        "synced_at": row["synced_at"],
    }


def escape_fts_query(q: str) -> str:
    tokens = [token.replace('"', "") for token in q.strip().split() if token.strip()]
    return " OR ".join(f'"{token}"' for token in tokens) if tokens else '""'
