"""作业时间线 SSE 广播封装（M5 实现）。

复用 ``app/core/sse_manager.py`` 的 ``SSEConnectionManager``（进程内直发 + Redis 跨进程广播），
作业事件走 broadcast，前端按 ``job_id`` 过滤（§10）。
"""
