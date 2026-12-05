"""M1 验收：插件探针的权限链路与 SSE 复用。

覆盖：
- `/verify/samples` 未携带令牌返回 401；
- 普通用户无 `module_verify:job:query` 返回 403；
- 超管可访问探针，证明插件自动发现与统一响应生效；
- `SSEConnectionManager.broadcast` 可被 verify 直接复用。
"""

from __future__ import annotations

import asyncio

from app.common.enums import RET
from app.core.sse_manager import SSEConnectionManager

LOGIN_PATH = "/system/auth/login"


def _login(client, username: str, password: str) -> dict[str, str]:
    """登录并返回鉴权头。"""
    resp = client.post(LOGIN_PATH, data={"username": username, "password": password})
    assert resp.status_code == 200, f"{username} 登录失败: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def test_verify_samples_requires_authentication(test_client) -> None:
    """未携带令牌时返回 401，证明路由已注册且鉴权链生效。"""
    resp = test_client.get("/verify/samples")
    assert resp.status_code == 401, resp.text
    body = resp.json()
    assert body["success"] is False
    assert body["status_code"] == 401


def test_verify_samples_rejects_user_without_permission(test_client) -> None:
    """普通用户没有 module_verify:job:query，直调探针应 403。"""
    headers = _login(test_client, "user", "123456")
    resp = test_client.get("/verify/samples", headers=headers)
    assert resp.status_code == 403, resp.text
    body = resp.json()
    assert body["success"] is False
    assert body["status_code"] == 403


def test_verify_samples_ok_for_superuser(test_client) -> None:
    """超管可通过探针，证明 /verify 前缀已由插件自动发现挂载。"""
    headers = _login(test_client, "admin", "admin123")
    resp = test_client.get("/verify/samples", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["code"] == RET.OK.code
    assert body["msg"] == RET.OK.msg
    assert body["success"] is True
    assert body["status_code"] == 200
    assert {item["sample_id"] for item in body["data"]} == {"auto", "multi", "unable", "agent", "agent-failure"}
    assert all(item["synthetic"] for item in body["data"])


async def test_sse_manager_broadcast_reusable() -> None:
    """verify 复用底座 SSEConnectionManager 的进程内广播链路。"""
    manager = SSEConnectionManager("verify-m1")
    queue: asyncio.Queue = asyncio.Queue()
    manager.connect(1, queue)
    try:
        await manager.broadcast({"event": "stage.entered", "job_id": "job-1"})
        message = queue.get_nowait()
        assert message["event"] == "stage.entered"
        assert message["job_id"] == "job-1"
    finally:
        manager.disconnect(1, queue)
