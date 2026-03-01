# Obsidian Semantic MCP 验证记录

*2026-03-01T15:32:12Z by Showboat 0.6.1*
<!-- showboat-id: bb2cc7aa-22f3-4abc-92df-8e9b63ae6580 -->

本文档记录本次交付的关键验证步骤，输出已对动态字段做标准化以保证可复验。

```bash
uv run obsidian-semantic-mcp --help
```

```output
                                                                                
 Usage: obsidian-semantic-mcp [OPTIONS] COMMAND [ARGS]...                       
                                                                                
 Obsidian semantic retrieval MCP + CLI                                          
                                                                                
╭─ Options ────────────────────────────────────────────────────────────────────╮
│ --install-completion          Install completion for the current shell.      │
│ --show-completion             Show completion for the current shell, to copy │
│                               it or customize the installation.              │
│ --help                        Show this message and exit.                    │
╰──────────────────────────────────────────────────────────────────────────────╯
╭─ Commands ───────────────────────────────────────────────────────────────────╮
│ init-config                                                                  │
│ index                                                                        │
│ query                                                                        │
│ stat                                                                         │
│ run-mcp                                                                      │
╰──────────────────────────────────────────────────────────────────────────────╯

```

```bash
uv run obsidian-semantic-mcp index --config .tmp/test-config.toml | uv run python -c 'import json,sys; d=json.load(sys.stdin); d["elapsed_seconds"]="__dynamic__"; print(json.dumps(d, ensure_ascii=False, indent=2))'
```

```output
{
  "scanned_files": 3,
  "indexed_files": 0,
  "skipped_files": 3,
  "deleted_files": 0,
  "failed_files": 0,
  "chunks_added": 0,
  "elapsed_seconds": "__dynamic__"
}
```

```bash
uv run obsidian-semantic-mcp stat --config .tmp/test-config.toml
```

```output
{
  "db_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/.runtime/lancedb",
  "file_count": 3,
  "chunk_count": 12,
  "default_top_k": 5,
  "embedding_model": "BAAI/bge-m3"
}
```

```bash
uv run obsidian-semantic-mcp query '如何避免无谓重建索引' --config .tmp/test-config.toml --top-k 2 --json
```

```output
{
  "query": "如何避免无谓重建索引",
  "count": 2,
  "results": [
    {
      "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md",
      "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md:3:3d59f3376b2ede0e",
      "chunk_index": 3,
      "score": 0.661576509475708,
      "start_line": 7,
      "end_line": 7,
      "mtime_ns": 1772378498737262726,
      "content": "后续要做增量索引，尽量根据文件 mtime 和 size 跳过未变化文件。"
    },
    {
      "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/notes/meeting-2026-03-01.md",
      "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/notes/meeting-2026-03-01.md:3:064a1974696da573",
      "chunk_index": 3,
      "score": 0.77435302734375,
      "start_line": 7,
      "end_line": 7,
      "mtime_ns": 1772378498745258726,
      "content": "如果笔记频繁变动，重复执行 index 也应该是增量更新而不是全量重算。"
    }
  ]
}
```

```bash
NO_PROXY=127.0.0.1,localhost uv run python .tmp/test_stdio_mcp.py
```

```output
{
  "tools": [
    "semantic_find"
  ],
  "is_error": false,
  "structured_content": {
    "query": "LanceDB",
    "top_k": 2,
    "count": 2,
    "results": [
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md:2:88729012a698ff75",
        "chunk_index": 2,
        "score": 0.6089021563529968,
        "start_line": 5,
        "end_line": 5,
        "mtime_ns": 1772378498737262726,
        "content": "LanceDB 的优势是列式存储、向量检索性能和 Python API 易用性，适合和 uv 项目结合。"
      },
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md:1:95dbacc2f3af5e3a",
        "chunk_index": 1,
        "score": 0.7195211052894592,
        "start_line": 3,
        "end_line": 3,
        "mtime_ns": 1772378498737262726,
        "content": "我们在 Obsidian 知识库里需要语义召回，重点关注 LanceDB 的本地化部署体验。"
      }
    ]
  }
}
```

```bash
NO_PROXY=127.0.0.1,localhost uv run python .tmp/test_streamable_http_mcp.py
```

```output
{
  "is_error": false,
  "structured_content": {
    "query": "localhost",
    "top_k": 2,
    "count": 2,
    "results": [
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/mcp-server.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/mcp-server.md:3:e48d0080505c8a2d",
        "chunk_index": 3,
        "score": 0.6941397190093994,
        "start_line": 7,
        "end_line": 7,
        "mtime_ns": 1772378498741260726,
        "content": "服务默认只监听在 localhost，避免意外暴露到公网。"
      },
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/notes/meeting-2026-03-01.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/notes/meeting-2026-03-01.md:2:1b2b1dafd9b6422d",
        "chunk_index": 2,
        "score": 0.910932719707489,
        "start_line": 5,
        "end_line": 5,
        "mtime_ns": 1772378498745258726,
        "content": "随后补 MCP 层，并通过 curl 验证 streamable HTTP 路径可访问。"
      }
    ]
  }
}
```

```bash
NO_PROXY=127.0.0.1,localhost uv run python .tmp/test_stdio_mcp.py
```

```output
{
  "tools": [
    "semantic_find"
  ],
  "is_error": false,
  "structured_content": {
    "query": "LanceDB",
    "top_k": 2,
    "count": 2,
    "results": [
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md:2:88729012a698ff75",
        "chunk_index": 2,
        "score": 0.6089021563529968,
        "start_line": 5,
        "end_line": 5,
        "mtime_ns": 1772378498737262726,
        "content": "LanceDB 的优势是列式存储、向量检索性能和 Python API 易用性，适合和 uv 项目结合。"
      },
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/vector-db.md:1:95dbacc2f3af5e3a",
        "chunk_index": 1,
        "score": 0.7195211052894592,
        "start_line": 3,
        "end_line": 3,
        "mtime_ns": 1772378498737262726,
        "content": "我们在 Obsidian 知识库里需要语义召回，重点关注 LanceDB 的本地化部署体验。"
      }
    ]
  }
}
```

```bash
NO_PROXY=127.0.0.1,localhost uv run python .tmp/test_streamable_http_mcp.py
```

```output
{
  "is_error": false,
  "structured_content": {
    "query": "localhost",
    "top_k": 2,
    "count": 2,
    "results": [
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/mcp-server.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/projects/mcp-server.md:3:e48d0080505c8a2d",
        "chunk_index": 3,
        "score": 0.6941397190093994,
        "start_line": 7,
        "end_line": 7,
        "mtime_ns": 1772378498741260726,
        "content": "服务默认只监听在 localhost，避免意外暴露到公网。"
      },
      {
        "file_path": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/notes/meeting-2026-03-01.md",
        "chunk_id": "/home/jerrylu/code/260301-llm-vectordb-uv-mcp/testdata/obsidian-vault/notes/meeting-2026-03-01.md:2:1b2b1dafd9b6422d",
        "chunk_index": 2,
        "score": 0.910932719707489,
        "start_line": 5,
        "end_line": 5,
        "mtime_ns": 1772378498745258726,
        "content": "随后补 MCP 层，并通过 curl 验证 streamable HTTP 路径可访问。"
      }
    ]
  }
}
```

```bash
.tmp/test_curl_normalized.sh
```

```output
{
  "http_code": 400,
  "error_message": "Bad Request: Missing session ID"
}
```
