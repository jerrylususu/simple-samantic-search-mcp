from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Literal

import typer

from .config import Settings, load_settings
from .mcp_server import create_mcp_server
from .storage import LanceSemanticIndex, parse_datetime_to_ns

app = typer.Typer(help="Obsidian semantic retrieval MCP + CLI")


def _resolve_targets(settings: Settings, targets: list[Path]) -> list[Path]:
    if targets:
        return targets
    if settings.obsidian_root:
        return [settings.obsidian_root]
    raise typer.BadParameter(
        "No target provided and obsidian_root is not configured. "
        "Use `index <path>` or set obsidian_root in config.toml"
    )


def _build_index(config: Path | None) -> tuple[Settings, LanceSemanticIndex]:
    settings = load_settings(config)
    index = LanceSemanticIndex(settings)
    index.initialize()
    return settings, index


@app.command()
def init_config(
    path: Path = typer.Argument(Path("config.toml"), help="Config file path"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing file"),
) -> None:
    target = path.expanduser().resolve()
    if target.exists() and not force:
        raise typer.BadParameter(f"Config already exists: {target}. Use --force to overwrite")

    template = """obsidian_root = \"./vault\"
db_path = \"./.lancedb\"
default_top_k = 8
max_chunk_chars = 1200
chunk_overlap_chars = 160

[embedding]
base_url = \"http://127.0.0.1:11434/v1\"
api_key = \"ollama\"
model = \"bge-m3\"
timeout_seconds = 60
batch_size = 32

[mcp]
name = \"obsidian-semantic-mcp\"
host = \"127.0.0.1\"
port = 8000
streamable_http_path = \"/mcp\"
"""
    target.write_text(template, encoding="utf-8")
    typer.echo(f"Wrote config template: {target}")


@app.command()
def index(
    targets: list[Path] = typer.Argument(None, help="Markdown file/dir paths"),
    config: Path | None = typer.Option(None, "--config", help="Path to config.toml"),
    prune_deleted: bool = typer.Option(
        True,
        "--prune-deleted/--no-prune-deleted",
        help="When indexing directories, remove records of deleted files",
    ),
) -> None:
    settings, db_index = _build_index(config)
    resolved_targets = _resolve_targets(settings, targets)
    report = db_index.index_paths(resolved_targets, prune_deleted=prune_deleted)
    typer.echo(json.dumps(asdict(report), ensure_ascii=False, indent=2))


@app.command()
def query(
    query_text: str = typer.Argument(..., help="Semantic query text"),
    config: Path | None = typer.Option(None, "--config", help="Path to config.toml"),
    top_k: int | None = typer.Option(None, "--top-k", min=1),
    since: str | None = typer.Option(None, "--since", help="ISO datetime, e.g. 2026-03-01T10:00:00+08:00"),
    until: str | None = typer.Option(None, "--until", help="ISO datetime, e.g. 2026-03-02T00:00:00Z"),
    path_glob: str | None = typer.Option(None, "--path-glob", help="Filter by fnmatch pattern"),
    target_path: Path | None = typer.Option(None, "--target-path", help="Restrict to file or directory"),
    as_json: bool = typer.Option(True, "--json/--text", help="Output format"),
) -> None:
    settings, db_index = _build_index(config)
    resolved_top_k = top_k if top_k else settings.default_top_k

    hits = db_index.semantic_search(
        query=query_text,
        top_k=resolved_top_k,
        since_ns=parse_datetime_to_ns(since),
        until_ns=parse_datetime_to_ns(until),
        path_glob=path_glob,
        target_path=target_path,
    )

    payload = {
        "query": query_text,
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

    if as_json:
        typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    typer.echo(f"query={payload['query']} count={payload['count']}")
    for idx, hit in enumerate(payload["results"], start=1):
        typer.echo(
            f"[{idx}] score={hit['score']:.6f} path={hit['file_path']} "
            f"line={hit['start_line']}-{hit['end_line']}"
        )
        typer.echo(hit["content"])
        typer.echo("-" * 60)


@app.command()
def stat(
    config: Path | None = typer.Option(None, "--config", help="Path to config.toml"),
) -> None:
    _, db_index = _build_index(config)
    typer.echo(json.dumps(db_index.stats(), ensure_ascii=False, indent=2))


@app.command("run-mcp")
def run_mcp(
    config: Path | None = typer.Option(None, "--config", help="Path to config.toml"),
    transport: Literal["stdio", "streamable-http"] = typer.Option(
        "stdio", "--transport"
    ),
    host: str | None = typer.Option(None, "--host", help="Override host"),
    port: int | None = typer.Option(None, "--port", min=1, max=65535, help="Override port"),
    auto_index: bool = typer.Option(
        False,
        "--auto-index",
        help="Index configured obsidian_root before serving",
    ),
    prune_deleted: bool = typer.Option(
        True,
        "--prune-deleted/--no-prune-deleted",
        help="Used together with --auto-index",
    ),
) -> None:
    settings = load_settings(config)
    if host is not None:
        settings.mcp_host = host
    if port is not None:
        settings.mcp_port = port

    db_index = LanceSemanticIndex(settings)
    db_index.initialize()

    if auto_index:
        if not settings.obsidian_root:
            raise typer.BadParameter("--auto-index requires obsidian_root in config")
        report = db_index.index_paths([settings.obsidian_root], prune_deleted=prune_deleted)
        typer.echo(json.dumps(asdict(report), ensure_ascii=False, indent=2))

    server = create_mcp_server(settings, db_index)
    server.run(transport=transport)


if __name__ == "__main__":
    app()
