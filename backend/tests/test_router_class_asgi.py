"""操作日志路由的 ASGI 采集分支。"""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, FastAPI, Form
from fastapi.responses import Response
from fastapi.testclient import TestClient

from app.core.router_class import OperationLogRoute


def _app() -> FastAPI:
    app = FastAPI()
    r = APIRouter(route_class=OperationLogRoute)
    @r.post("/ok")
    async def ok():
        return {"a": 1}
    @r.post("/form")
    async def form(x: str = Form(...)):
        return {"x": x}
    @r.post("/big")
    async def big():
        return {"a": "x" * 5000}
    @r.post("/badjson")
    async def badjson():
        return Response("{bad", media_type="application/json")
    @r.post("/plain")
    async def plain():
        return Response("plain", media_type="text/plain")
    app.include_router(r)
    return app


def test_operation_log_keeps_existing_background_task(monkeypatch) -> None:
    """操作日志改写 background 时必须保留业务 BackgroundTasks（如 verify 运行作业）。"""
    import app.core.router_class as m

    calls: list[str] = []

    async def business_task() -> None:
        calls.append("business")

    async def log_task(log_data) -> None:
        calls.append("log")

    monkeypatch.setattr(m, "_write_operation_log_async", log_task)

    app = FastAPI()
    router = APIRouter(route_class=OperationLogRoute)

    @router.post("/bg")
    async def bg(background_tasks: BackgroundTasks) -> dict[str, bool]:
        background_tasks.add_task(business_task)
        return {"ok": True}

    app.include_router(router)
    with TestClient(app) as client:
        assert client.post("/bg", json={}).status_code == 200

    assert calls == ["business", "log"]


def test_router_asgi_paths(monkeypatch) -> None:
    import app.core.router_class as m
    c = TestClient(_app())
    assert c.post("/ok", json={"a": 1}).status_code == 200
    assert c.post("/form", data={"x": "y"}).status_code == 200
    assert c.post("/big", json={"a": "x" * 10000}).status_code == 200
    assert c.post("/badjson").status_code == 200
    assert c.post("/plain").status_code == 200
    monkeypatch.setattr(m, "_redact_sensitive", lambda x: (_ for _ in ()).throw(RuntimeError("x")))
    assert c.post("/ok", json={"a": 1}).status_code == 200
    assert c.post("/form", content=b"bad", headers={"content-type": "multipart/form-data; boundary=x"}).status_code in (200, 400, 422)
