"""Wiki read tools over the company's Markdown pages (demo-company/wiki)."""

import re
from pathlib import Path

from pydantic import BaseModel

from connectors.base import ToolError, tool
from connectors.settings import Settings

WORD = re.compile(r"[a-z0-9]+")


class WikiSection(BaseModel):
    heading: str
    text: str


class WikiPage(BaseModel):
    path: str
    title: str
    sections: list[WikiSection] = []


class SearchHit(BaseModel):
    path: str
    title: str
    score: float
    snippet: str


class WikiConnector:
    def __init__(self, settings: Settings) -> None:
        self.root = settings.demo_company_dir / "wiki"

    def _resolve(self, path: str) -> Path:
        full = (self.root / path).resolve()
        if not full.is_relative_to(self.root.resolve()) or full.suffix != ".md":
            raise ToolError("wiki", f"not a wiki page: {path}")
        if not full.exists():
            raise ToolError("wiki", f"page not found: {path}")
        return full

    @staticmethod
    def _parse(path: str, text: str) -> WikiPage:
        title, sections, heading, lines = path, [], "Introduction", []
        for line in text.splitlines():
            if line.startswith("# ") and title == path:
                title = line[2:].strip()
            elif line.startswith("## "):
                if any(part.strip() for part in lines):
                    sections.append(WikiSection(heading=heading, text="\n".join(lines).strip()))
                heading, lines = line[3:].strip(), []
            else:
                lines.append(line)
        if any(part.strip() for part in lines):
            sections.append(WikiSection(heading=heading, text="\n".join(lines).strip()))
        return WikiPage(path=path, title=title, sections=sections)

    def _all_pages(self) -> list[WikiPage]:
        return [
            self._parse(str(file.relative_to(self.root)), file.read_text())
            for file in sorted(self.root.rglob("*.md"))
        ]

    @tool("wiki")
    def list_pages(self) -> list[WikiPage]:
        """Every page with its title; sections left out to keep the list short."""
        return [WikiPage(path=page.path, title=page.title) for page in self._all_pages()]

    @tool("wiki")
    def read_page(self, path: str) -> WikiPage:
        return self._parse(path, self._resolve(path).read_text())

    @tool("wiki")
    def search(self, query: str, limit: int = 5) -> list[SearchHit]:
        terms = set(WORD.findall(query.lower()))
        hits = []
        for page in self._all_pages():
            for section in page.sections:
                words = WORD.findall(f"{section.heading} {section.text}".lower())
                score = sum(words.count(term) for term in terms)
                if score:
                    hits.append(SearchHit(
                        path=page.path,
                        title=f"{page.title} › {section.heading}",
                        score=score,
                        snippet=section.text[:280],
                    ))
        return sorted(hits, key=lambda hit: hit.score, reverse=True)[:limit]
