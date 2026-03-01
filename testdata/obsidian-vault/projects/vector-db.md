# 向量数据库选型记录

我们在 Obsidian 知识库里需要语义召回，重点关注 LanceDB 的本地化部署体验。

LanceDB 的优势是列式存储、向量检索性能和 Python API 易用性，适合和 uv 项目结合。

后续要做增量索引，尽量根据文件 mtime 和 size 跳过未变化文件。
