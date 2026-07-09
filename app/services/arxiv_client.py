from __future__ import annotations

import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime

from app.services.text_utils import normalize_space


ARXIV_API = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"


@dataclass
class ArxivPaper:
    arxiv_id: str
    title: str
    abstract: str
    authors: list[str]
    categories: list[str]
    topic: str
    published_at: str
    updated_at: str
    arxiv_url: str
    pdf_url: str


class ArxivClient:
    def __init__(self, delay_seconds: int = 3) -> None:
        self.delay_seconds = delay_seconds

    def fetch_latest(self, topic: str, max_results: int) -> list[ArxivPaper]:
        query = urllib.parse.urlencode(
            {
                "search_query": f'all:"{topic}"',
                "start": 0,
                "max_results": max_results,
                "sortBy": "lastUpdatedDate",
                "sortOrder": "descending",
            }
        )
        url = f"{ARXIV_API}?{query}"
        request = urllib.request.Request(url, headers={"User-Agent": "research-intelligence-hub/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()

        if self.delay_seconds:
            time.sleep(self.delay_seconds)
        return parse_arxiv_feed(payload, topic)


def parse_arxiv_feed(payload: bytes, topic: str) -> list[ArxivPaper]:
    root = ET.fromstring(payload)
    papers = []
    for entry in root.findall(f"{ATOM}entry"):
        id_url = normalize_space(entry.findtext(f"{ATOM}id"))
        arxiv_id = id_url.rstrip("/").split("/")[-1]
        title = normalize_space(entry.findtext(f"{ATOM}title"))
        abstract = normalize_space(entry.findtext(f"{ATOM}summary"))
        published_at = iso_or_empty(entry.findtext(f"{ATOM}published"))
        updated_at = iso_or_empty(entry.findtext(f"{ATOM}updated"))
        authors = [
            normalize_space(author.findtext(f"{ATOM}name"))
            for author in entry.findall(f"{ATOM}author")
            if normalize_space(author.findtext(f"{ATOM}name"))
        ]
        categories = [
            category.attrib.get("term", "")
            for category in entry.findall(f"{ATOM}category")
            if category.attrib.get("term")
        ]
        pdf_url = ""
        arxiv_url = id_url
        for link in entry.findall(f"{ATOM}link"):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href", "")
            if link.attrib.get("rel") == "alternate":
                arxiv_url = link.attrib.get("href", arxiv_url)

        papers.append(
            ArxivPaper(
                arxiv_id=arxiv_id,
                title=title,
                abstract=abstract,
                authors=authors,
                categories=categories,
                topic=topic,
                published_at=published_at,
                updated_at=updated_at,
                arxiv_url=arxiv_url,
                pdf_url=pdf_url,
            )
        )
    return papers


def iso_or_empty(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
    except ValueError:
        return value
