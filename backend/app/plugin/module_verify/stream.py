"""作业时间线 SSE 广播封装（M3）。

复用 ``app/core/sse_manager.py`` 的 ``SSEConnectionManager``（进程内直发 + Redis 跨进程广播）。
SSE 管理器按「用户 / 全体」路由、无 job 维度，因此作业事件用 ``broadcast`` 推送，
事件载荷内携带 ``job_id``；事件端点按 job_id 过滤后再下发。
"""

from typing import Any

from app.core.logger import logger
from app.core.sse_manager import SSEConnectionManager

verify_stream_manager = SSEConnectionManager(channel="verify")


async def publish(event: str, job_id: int, **payload: Any) -> None:
    """广播一条作业事件（尽力而为，失败不影响业务）。"""
    try:
        await verify_stream_manager.broadcast({"event": event, "job_id": job_id, **payload})
    except Exception as exc:
        logger.warning("名单核验事件广播失败（不影响业务）: event={}, job_id={}, error={}", event, job_id, exc)
