"""作业后台执行器（M4 实现）。

载体：FastAPI ``BackgroundTasks`` + ``asyncio.Semaphore(row_concurrency)``（默认 4），
不占用请求线程；取消标志在「取新行前 / 每轮 BLOCK 前 / 每次工具调用前」三个检查点读取，
详见 docs/design/HLD.md §5.7 与 docs/design/LLD.md §10.3.5–10.3.6。
"""
