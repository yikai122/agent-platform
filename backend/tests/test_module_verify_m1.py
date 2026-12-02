"""M1 验收：插件探针的权限链路与 SSE 广播复用。

覆盖：
- `/verify/ping` 对无权限用户返回 403（FR-10 / A12）
- 超管可访问探针，证明插件自动发现与统一响应生效
- `SSEConnectionManager.broadcast` 可被 verify 直接复用（A6 的机制验证）
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from typing import Any

from app.common.enums import RET
from app.core.sse_manager import SSEConnectionManager

LOGIN_PATH = "/system/auth/login"


def _login(client, username: str, password: str) -> dict[str, str]:
    """登录并返回鉴权头。"""
    resp = client.post(LOGIN_PATH, data={"username": username, "password": password})
    assert resp.status_code == 200, f"{username} 登录失败: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def _flatten_menu(nodes: list[dict[str, Any]] | None) -> Iterator[dict[str, Any]]:
    """递归展开菜单树，便于按 route_name 定位节点。"""
    for node in nodes or []:
        yield node
        yield from _flatten_menu(node.get("children"))


def test_verify_ping_requires_authentication(test_client) -> None:
    """未携带令牌时返回 401，证明路由已注册且鉴权链生效。"""
    resp = test_client.get("/verify/ping")
    assert resp.status_code == 401, resp.text
    body = resp.json()
    assert body["success"] is False
    assert body["status_code"] == 401


def test_verify_ping_rejects_user_without_permission(test_client) -> None:
    """viewer 语义（普通用户）没有 module_verify:job:query，直调探针应 403。"""
    headers = _login(test_client, "user", "123456")
    resp = test_client.get("/verify/ping", headers=headers)
    assert resp.status_code == 403, resp.text
    body = resp.json()
    assert body["success"] is False
    assert body["status_code"] == 403


def test_verify_ping_ok_for_superuser(test_client) -> None:
    """超管可通过探针，证明 /verify 前缀已由插件自动发现挂载。"""
    headers = _login(test_client, "admin", "admin123")
    resp = test_client.get("/verify/ping", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["code"] == RET.OK.code
    assert body["msg"] == "pong"
    assert body["success"] is True
    assert body["status_code"] == 200
    assert body["data"] == {"pong": True, "username": "admin"}


def test_verify_menu_registered(test_client) -> None:
    """M1 菜单可见：目录与作业列表页的路由、组件、权限码均已入库。"""
    headers = _login(test_client, "admin", "admin123")
    resp = test_client.get("/system/menu/tree", headers=headers)
    assert resp.status_code == 200, resp.text

    menus = {node["route_name"]: node for node in _flatten_menu(resp.json()["data"]) if node.get("route_name")}
    assert "Verify" in menus
    assert "VerifyList" in menus

    directory = menus["Verify"]
    assert directory["type"] == 1
    assert directory["route_path"] == "/verify"
    assert directory["redirect"] == "/verify/list"
    assert directory["scope"] == "web"

    page = menus["VerifyList"]
    assert page["type"] == 2
    assert page["parent_id"] == directory["id"]
    assert page["route_path"] == "/verify/list"
    assert page["component_path"] == "module_verify/list/index"
    assert page["permission"] == "module_verify:job:query"
    assert page["keep_alive"] is True
    assert page["hidden"] is False
    assert page["scope"] == "web"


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
