
我有个需求，需要对一些本地文件做处理和召回；我已经安装好了 claude code，但是它只有基于 grep 的纯文本能力，没有语义信息

我想实现一个  mcp，以 python 项目的形式，uv run ... 来运行，支持两种模式，一种是作为 mcp，提供一个 semantic_find 接口，让大模型搜索（query，可能还有 time_range？），返回文本块和路径（可以再想想？），另一个是作为 cli，支持传入文件或者文件夹 做 index，支持手动 query 用来调试问题，以及一个 stat 看一些统计信息

注意索引的对象是 obsidian 仓库，笔记可能频繁更新，需要思考如何尽量增量更新，不要无谓浪费算力

这个 mcp 需要支持 stdio 和 streamable http 两种模式（默认只监听在 localhost）

我会用ollama 运行 embedding 和 llm api，只要兼容 openai 接口就行（base url 指向本地）

有个配置文件（支持可选的环境变量 override）

技术栈上，向量数据用 lancedb，其他的选主流/标准组件就好

我觉得这个项目不错，你可以clone到当前目录下一个子文件夹参考下，参考完之后删除
https://github.com/felix-windsor/Obsidian-Lumina-MCP

你可以自己生成一些测试md
测试llm的时候，用托管的api，参数在 llm-info.json （敏感信息和临时验证的东西加 gitignore，不要污染代码库）

用 curl 测试的话记得 NO_PROXY


用 showboat 记录验证结果

自己拆任务到 task.md，每次做完一点追加更新 progress.md （都是简体中文）


