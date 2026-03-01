from __future__ import annotations

from typing import Any
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .config import Settings
from .storage import LanceSemanticIndex, parse_datetime_to_ns


def create_mcp_server(settings: Settings, index: LanceSemanticIndex) -> FastMCP:
    mcp = FastMCP(
        name=settings.mcp_name,
        log_level="WARNING",
        host=settings.mcp_host,
        port=settings.mcp_port,
        streamable_http_path=settings.mcp_streamable_http_path,
    )

    @mcp.tool(
        name="semantic_find",
        description=(
            "Semantic retrieval over indexed Obsidian markdown chunks. "
            "Supports time range and path filtering."
        ),
        structured_output=True,
    )
    def semantic_find(
        query: str,
        top_k: int | None = None,
        since: str | None = None,
        until: str | None = None,
        path_glob: str | None = None,
        target_path: str | None = None,
    ) -> dict[str, Any]:
        resolved_top_k = top_k if top_k is not None else settings.default_top_k
        since_ns = parse_datetime_to_ns(since)
        until_ns = parse_datetime_to_ns(until)

        hits = index.semantic_search(
            query=query,
            top_k=resolved_top_k,
            since_ns=since_ns,
            until_ns=until_ns,
            path_glob=path_glob,
            target_path=Path(target_path) if target_path else None,
        )

        return {
            "query": query,
            "top_k": resolved_top_k,
            "count": len(hits),
            "results": [
                {
                    "file_path": h.file_path,
                    "chunk_id": h.chunk_id,
                    "chunk_index": h.chunk_index,
                    "score": h.score,
                    "start_line": h.start_line,
                    "end_line": h.end_line,
                    "mtime_ns": h.mtime_ns,
                    "content": h.content,
                }
                for h in hits
            ],
        }

    return mcp
