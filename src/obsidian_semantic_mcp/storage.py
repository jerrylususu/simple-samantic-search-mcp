from __future__ import annotations

import fnmatch
import hashlib
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import lancedb

from .config import Settings
from .embeddings import EmbeddingClient
from .markdown_chunker import split_markdown_into_chunks


def _sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _to_abs(path: Path) -> Path:
    return path.expanduser().resolve()


def _should_include(rel_path: str, settings: Settings) -> bool:
    rel = rel_path.replace("\\", "/")
    if settings.include_globs and not any(
        fnmatch.fnmatch(rel, pattern) for pattern in settings.include_globs
    ):
        return False
    if any(fnmatch.fnmatch(rel, pattern) for pattern in settings.exclude_globs):
        return False
    return True


@dataclass(slots=True)
class IndexReport:
    scanned_files: int = 0
    indexed_files: int = 0
    skipped_files: int = 0
    deleted_files: int = 0
    failed_files: int = 0
    chunks_added: int = 0
    elapsed_seconds: float = 0.0


@dataclass(slots=True)
class SearchHit:
    file_path: str
    chunk_id: str
    chunk_index: int
    score: float
    content: str
    start_line: int
    end_line: int
    mtime_ns: int


class LanceSemanticIndex:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.embedding = EmbeddingClient(settings)
        self.db = None
        self.chunk_table = None
        self.file_table = None

    def initialize(self) -> None:
        self.settings.db_path.mkdir(parents=True, exist_ok=True)
        self.db = lancedb.connect(self.settings.db_path)

        table_names = set(self.db.table_names())

        if self.settings.chunk_table in table_names:
            self.chunk_table = self.db.open_table(self.settings.chunk_table)
        else:
            dim = self.embedding.probe_dimension()
            bootstrap = [
                {
                    "id": "__bootstrap__",
                    "file_path": "",
                    "chunk_index": 0,
                    "content": "",
                    "start_line": 0,
                    "end_line": 0,
                    "mtime_ns": 0,
                    "size_bytes": 0,
                    "indexed_at_ns": 0,
                    "vector": [0.0] * dim,
                }
            ]
            self.chunk_table = self.db.create_table(
                self.settings.chunk_table, data=bootstrap, mode="create"
            )
            self.chunk_table.delete("id = '__bootstrap__'")

        if self.settings.file_table in table_names:
            self.file_table = self.db.open_table(self.settings.file_table)
        else:
            bootstrap = [
                {
                    "file_path": "__bootstrap__",
                    "mtime_ns": 0,
                    "size_bytes": 0,
                    "chunk_count": 0,
                    "indexed_at_ns": 0,
                }
            ]
            self.file_table = self.db.create_table(
                self.settings.file_table, data=bootstrap, mode="create"
            )
            self.file_table.delete("file_path = '__bootstrap__'")

    def _ensure_initialized(self) -> None:
        if self.chunk_table is None or self.file_table is None:
            raise RuntimeError("Index is not initialized; call initialize() first")

    def _load_file_meta_map(self) -> dict[str, dict[str, int]]:
        self._ensure_initialized()
        rows = self.file_table.search().limit(10_000_000).to_list()
        result: dict[str, dict[str, int]] = {}
        for row in rows:
            file_path = str(row["file_path"])
            result[file_path] = {
                "mtime_ns": int(row.get("mtime_ns", 0)),
                "size_bytes": int(row.get("size_bytes", 0)),
                "chunk_count": int(row.get("chunk_count", 0)),
            }
        return result

    def _delete_file_records(self, abs_path: str) -> None:
        self._ensure_initialized()
        q = _sql_quote(abs_path)
        self.chunk_table.delete(f"file_path = {q}")
        self.file_table.delete(f"file_path = {q}")

    def _upsert_file_meta(
        self, abs_path: str, mtime_ns: int, size_bytes: int, chunk_count: int
    ) -> None:
        self._ensure_initialized()
        q = _sql_quote(abs_path)
        self.file_table.delete(f"file_path = {q}")
        self.file_table.add(
            [
                {
                    "file_path": abs_path,
                    "mtime_ns": mtime_ns,
                    "size_bytes": size_bytes,
                    "chunk_count": chunk_count,
                    "indexed_at_ns": time.time_ns(),
                }
            ]
        )

    def _iter_markdown_files_in_dir(self, root: Path) -> list[Path]:
        files: list[Path] = []
        for path in root.rglob("*.md"):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if _should_include(rel, self.settings):
                files.append(path.resolve())
        files.sort()
        return files

    def _index_single_file(
        self,
        abs_path: Path,
        meta_map: dict[str, dict[str, int]],
        report: IndexReport,
    ) -> None:
        self._ensure_initialized()
        report.scanned_files += 1

        if abs_path.suffix.lower() != ".md":
            report.skipped_files += 1
            return

        stat = abs_path.stat()
        abs_str = str(abs_path)

        previous = meta_map.get(abs_str)
        if previous and previous["mtime_ns"] == stat.st_mtime_ns and previous["size_bytes"] == stat.st_size:
            report.skipped_files += 1
            return

        text = abs_path.read_text(encoding="utf-8", errors="ignore")
        chunks = split_markdown_into_chunks(
            markdown_text=text,
            max_chunk_chars=self.settings.max_chunk_chars,
            chunk_overlap_chars=self.settings.chunk_overlap_chars,
        )

        self.chunk_table.delete(f"file_path = {_sql_quote(abs_str)}")

        batch_size = max(1, self.settings.embedding_batch_size)
        indexed_at_ns = time.time_ns()

        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            vectors = self.embedding.embed_texts([c.content for c in batch])
            rows = []
            for i, (chunk, vector) in enumerate(zip(batch, vectors, strict=True)):
                chunk_index = start + i
                content_hash = hashlib.sha1(chunk.content.encode("utf-8")).hexdigest()[:16]
                chunk_id = f"{abs_str}:{chunk_index}:{content_hash}"
                rows.append(
                    {
                        "id": chunk_id,
                        "file_path": abs_str,
                        "chunk_index": chunk_index,
                        "content": chunk.content,
                        "start_line": chunk.start_line,
                        "end_line": chunk.end_line,
                        "mtime_ns": stat.st_mtime_ns,
                        "size_bytes": stat.st_size,
                        "indexed_at_ns": indexed_at_ns,
                        "vector": vector,
                    }
                )
            if rows:
                self.chunk_table.add(rows)

        self._upsert_file_meta(
            abs_path=abs_str,
            mtime_ns=stat.st_mtime_ns,
            size_bytes=stat.st_size,
            chunk_count=len(chunks),
        )

        report.indexed_files += 1
        report.chunks_added += len(chunks)

    def index_paths(self, targets: list[Path], prune_deleted: bool = True) -> IndexReport:
        self._ensure_initialized()
        started = time.time()
        report = IndexReport()

        meta_map = self._load_file_meta_map()
        seen_paths: set[str] = set()
        processed_paths: set[str] = set()
        directory_targets: list[Path] = []

        for target in targets:
            abs_target = _to_abs(target)
            if not abs_target.exists():
                report.failed_files += 1
                continue

            if abs_target.is_file():
                abs_target_str = str(abs_target)
                if abs_target_str in processed_paths:
                    continue
                try:
                    self._index_single_file(abs_target, meta_map, report)
                    seen_paths.add(abs_target_str)
                    processed_paths.add(abs_target_str)
                except Exception:
                    report.failed_files += 1
                continue

            if abs_target.is_dir():
                directory_targets.append(abs_target)
                for file_path in self._iter_markdown_files_in_dir(abs_target):
                    file_path_str = str(file_path)
                    seen_paths.add(file_path_str)
                    if file_path_str in processed_paths:
                        continue
                    try:
                        self._index_single_file(file_path, meta_map, report)
                        processed_paths.add(file_path_str)
                    except Exception:
                        report.failed_files += 1
                continue

            report.failed_files += 1

        if prune_deleted:
            for dir_target in directory_targets:
                prefix = str(dir_target) + "/"
                for indexed_file_path in list(meta_map.keys()):
                    if indexed_file_path.startswith(prefix) and indexed_file_path not in seen_paths:
                        self._delete_file_records(indexed_file_path)
                        report.deleted_files += 1

        report.elapsed_seconds = time.time() - started
        return report

    def semantic_search(
        self,
        query: str,
        top_k: int,
        since_ns: int | None = None,
        until_ns: int | None = None,
        path_glob: str | None = None,
        target_path: Path | None = None,
    ) -> list[SearchHit]:
        self._ensure_initialized()
        if top_k <= 0:
            return []

        query_vec = self.embedding.embed_texts([query])[0]

        fetch_k = min(max(top_k * 6, top_k), 500)
        builder = self.chunk_table.search(query_vec).limit(fetch_k)

        where_clauses: list[str] = []
        if since_ns is not None:
            where_clauses.append(f"mtime_ns >= {since_ns}")
        if until_ns is not None:
            where_clauses.append(f"mtime_ns <= {until_ns}")
        if where_clauses:
            builder = builder.where(" AND ".join(where_clauses))

        rows = builder.to_list()

        target_abs: Path | None = _to_abs(target_path) if target_path else None

        hits: list[SearchHit] = []
        for row in rows:
            file_path = str(row.get("file_path", ""))
            if path_glob and not fnmatch.fnmatch(file_path, path_glob):
                continue

            if target_abs is not None:
                if target_abs.is_file() and file_path != str(target_abs):
                    continue
                if target_abs.is_dir() and not file_path.startswith(str(target_abs) + "/"):
                    continue

            hits.append(
                SearchHit(
                    file_path=file_path,
                    chunk_id=str(row.get("id", "")),
                    chunk_index=int(row.get("chunk_index", 0)),
                    score=float(row.get("_distance", 0.0)),
                    content=str(row.get("content", "")),
                    start_line=int(row.get("start_line", 0)),
                    end_line=int(row.get("end_line", 0)),
                    mtime_ns=int(row.get("mtime_ns", 0)),
                )
            )

        hits.sort(key=lambda h: h.score)
        return hits[:top_k]

    def stats(self) -> dict[str, int | str]:
        self._ensure_initialized()
        file_count = int(self.file_table.count_rows())
        chunk_count = int(self.chunk_table.count_rows())
        return {
            "db_path": str(self.settings.db_path),
            "file_count": file_count,
            "chunk_count": chunk_count,
            "default_top_k": int(self.settings.default_top_k),
            "embedding_model": self.settings.embedding_model,
        }


def parse_datetime_to_ns(value: str | None) -> int | None:
    if not value:
        return None
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    return int(dt.timestamp() * 1_000_000_000)
