# Obsidian Semantic MCP (Python + uv + LanceDB)

一个可直接 `uv run ...` 启动的项目，提供两种工作模式：

1. MCP 服务：暴露 `semantic_find` 工具给大模型调用。
2. CLI 调试：支持 `index` / `query` / `stat`。

满足目标：
- 向量库使用 LanceDB。
- embedding / LLM 接口兼容 OpenAI（可接 Ollama 或托管 API）。
- 支持 `stdio` 与 `streamable-http` 两种 MCP 传输。
- 面向 Obsidian 的增量索引（避免无谓重算）。

## 安装与运行

```bash
uv sync
uv run obsidian-semantic-mcp --help
```

## 配置

复制模板后按需修改：

```bash
cp config.example.toml config.toml
```

核心字段：
- `obsidian_root`: Obsidian vault 根目录。
- `db_path`: LanceDB 存储目录。
- `[embedding].base_url`: OpenAI-compatible base URL（如 Ollama: `http://127.0.0.1:11434/v1`）。
- `[embedding].api_key`: API Key（Ollama 可用任意占位值）。
- `[embedding].model`: embedding 模型名。

### 环境变量覆盖

支持 `OSMCP_` 前缀覆盖同名字段，例如：

```bash
export OSMCP_OBSIDIAN_ROOT=/abs/path/to/vault
export OSMCP_EMBEDDING_BASE_URL=http://127.0.0.1:11434/v1
export OSMCP_EMBEDDING_MODEL=bge-m3
export OSMCP_DEFAULT_TOP_K=10
```

也可通过 `OSMCP_CONFIG=/path/to/config.toml` 指定配置文件。

## CLI 用法

### 1) 索引（增量）

```bash
uv run obsidian-semantic-mcp index --config config.toml
```

也可直接指定目标文件/目录：

```bash
uv run obsidian-semantic-mcp index /path/to/vault
uv run obsidian-semantic-mcp index /path/to/file.md
```

增量策略：
- 通过 `mtime_ns + size_bytes` 判断文件是否变化。
- 未变化文件直接跳过。
- 目录索引默认启用 `--prune-deleted`，会清理已删除文件的历史向量记录。

### 2) 手动语义查询

```bash
uv run obsidian-semantic-mcp query "如何避免重复重建索引" --config config.toml --top-k 5 --json
```

支持过滤：
- `--since` / `--until`（ISO 时间，如 `2026-03-01T00:00:00Z`）
- `--path-glob`（`fnmatch` 模式）
- `--target-path`（限定某个目录或文件）

### 3) 统计信息

```bash
uv run obsidian-semantic-mcp stat --config config.toml
```

## MCP 用法

### stdio

```bash
uv run obsidian-semantic-mcp run-mcp --config config.toml --transport stdio
```

### streamable-http（默认仅 localhost）

```bash
uv run obsidian-semantic-mcp run-mcp --config config.toml --transport streamable-http --host 127.0.0.1 --port 8000
```

默认路径：`/mcp`。

## MCP 工具

### `semantic_find`

入参：
- `query: str`（必填）
- `top_k: int`（可选）
- `since: str`（可选，ISO 时间）
- `until: str`（可选，ISO 时间）
- `path_glob: str`（可选）
- `target_path: str`（可选）

返回：
- `file_path`
- `chunk_id`
- `chunk_index`
- `score`
- `start_line`
- `end_line`
- `mtime_ns`
- `content`

## 使用托管参数测试（llm-info.json）

你可以把本地 `llm-info.json` 写入临时配置（不入库），例如：

```bash
uv run python - <<'PY'
import json, pathlib
root = pathlib.Path('.').resolve()
info = json.loads(pathlib.Path('llm-info.json').read_text())
pathlib.Path('.tmp').mkdir(exist_ok=True)
pathlib.Path('.tmp/test-config.toml').write_text(f'''obsidian_root = "{(root / 'testdata/obsidian-vault').as_posix()}"
db_path = "{(root / 'testdata/.runtime/lancedb').as_posix()}"

[embedding]
base_url = "{info['base_url']}"
api_key = "{info['api_key']}"
model = "{info['embedding_model']}"
''', encoding='utf-8')
print('written .tmp/test-config.toml')
PY
```

## curl 调试 streamable-http

有代理环境时请显式设置 `NO_PROXY`：

```bash
NO_PROXY=127.0.0.1,localhost curl -i http://127.0.0.1:8000/mcp
```

`/mcp` 是 MCP 协议端点，不是普通 REST API；`406/400` 这类响应可用于确认端口与路径已通。

## 项目结构

```text
src/obsidian_semantic_mcp/
  cli.py              # CLI 入口
  config.py           # 配置加载 + 环境变量覆盖
  embeddings.py       # OpenAI-compatible embedding 客户端
  markdown_chunker.py # Markdown 切块
  mcp_server.py       # MCP 工具注册
  storage.py          # LanceDB 索引/检索/增量更新核心
```
