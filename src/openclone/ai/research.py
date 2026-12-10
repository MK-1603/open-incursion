"""Multi-Model Research Orchestrator and Web Source Retrieval Tool."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

from src.openclone.ai.manager import AIProviderManager


UrlFetcher = Callable[[str, float], str]


def default_url_fetcher(url: str, timeout: float) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "OpenClone-Research/3.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


class WebResearchTool:
    """Retrieves real web search / URL snippets and preserves source citations."""

    def __init__(self, fetcher: Optional[UrlFetcher] = None) -> None:
        self.fetcher = fetcher or default_url_fetcher
        self.search_history: List[Dict[str, Any]] = []

    def search(self, query: str, timeout: float = 8.0) -> Dict[str, Any]:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://api.duckduckgo.com/?q={encoded}&format=json&no_html=1&skip_disambig=1"
        sources: List[Dict[str, str]] = []
        error = ""
        try:
            raw = self.fetcher(url, timeout)
            data = json.loads(raw)
            if data.get("AbstractText") and data.get("AbstractURL"):
                sources.append({
                    "title": data.get("Heading", query),
                    "url": data["AbstractURL"],
                    "snippet": data["AbstractText"][:400],
                })
            for item in data.get("RelatedTopics", [])[:5]:
                if isinstance(item, dict) and item.get("FirstURL") and item.get("Text"):
                    sources.append({
                        "title": item["Text"][:80],
                        "url": item["FirstURL"],
                        "snippet": item["Text"][:300],
                    })
        except Exception as exc:
            error = str(exc)

        record = {"query": query, "source_count": len(sources), "sources": sources, "error": error}
        self.search_history.append(record)
        return record

    def fetch_url(self, url: str, timeout: float = 8.0) -> Dict[str, Any]:
        if not url.startswith(("https://", "http://")):
            return {"ok": False, "url": url, "error": "Only http/https URLs are supported."}
        try:
            html = self.fetcher(url, timeout)
            text = re.sub(r"<[^>]+>", " ", html)
            text = re.sub(r"\s+", " ", text).strip()[:2000]
            return {"ok": True, "url": url, "excerpt": text}
        except Exception as exc:
            return {"ok": False, "url": url, "error": str(exc)}


class MultiModelResearchOrchestrator:
    """Decomposes research topics, runs live retrieval + multi-model analysis, and preserves citations."""

    def __init__(self, manager: AIProviderManager, web_tool: Optional[WebResearchTool] = None) -> None:
        self.manager = manager
        self.web_tool = web_tool or WebResearchTool()

    def research(
        self,
        topic: str,
        *,
        providers: Optional[List[str]] = None,
        include_web: bool = True,
    ) -> Dict[str, Any]:
        subtopics = [
            f"Core architecture and concepts of {topic}",
            f"Tradeoffs, failure modes, and security considerations for {topic}",
        ]
        web_results = self.web_tool.search(topic) if include_web else {"sources": [], "error": "web_disabled"}
        sources = web_results.get("sources", [])

        target_providers = providers or self.manager.registry.list_ids()
        prompt = (
            f"Analyze the engineering topic: {topic}\n"
            f"Subtopics: {'; '.join(subtopics)}\n"
            "Provide concise, technical, falsifiable points."
        )
        comparison = self.manager.execution.compare(prompt, providers=target_providers)
        return {
            "topic": topic,
            "subtopics": subtopics,
            "source_backed_claims": sources,
            "web_retrieval_error": web_results.get("error", ""),
            "model_generated_analysis": comparison["responses"],
            "provider_failures": comparison["failures"],
            "note": (
                "Source-backed claims come strictly from retrieved URLs; model outputs are clearly separated."
            ),
        }
