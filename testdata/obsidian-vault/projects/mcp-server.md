# MCP 服务设计

MCP 需要支持 stdio 和 streamable HTTP 两种传输方式，方便 Claude Code 和其他客户端接入。

semantic_find 工具应返回路径、分数、文本块和行号，便于模型引用原文。

服务默认只监听在 localhost，避免意外暴露到公网。
