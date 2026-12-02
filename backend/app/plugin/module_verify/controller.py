"""名单核验插件控制器。

自动发现规则：``app/plugin/module_verify/controller.py`` 顶层 ``APIRouter`` 实例
会被挂载到 ``/verify`` 前缀下，因此这里的 ``/ping`` 实际路径为 ``/verify/ping``。

接口范围：作业导入/列表/详情/运行/取消、行结果与 trace、SSE 时间线。
"""

import asyncio
from collections.abc import AsyncGenerator
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Body, Depends, File, Form, Path, Query, Request, Security, UploadFile, status
from fastapi.responses import JSONResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute
from app.core.sse_manager import SSE_QUEUE_MAX_SIZE

from .executor import execute_job
from .schema import (
    VerifyJobOutSchema,
    VerifyJobQueryParam,
    VerifyRowOutSchema,
    VerifyRowQueryParam,
    VerifyRunSchema,
    VerifyTraceOutSchema,
)
from .service import VerifyService
from .stream import verify_stream_manager

VerifyRouter = APIRouter(route_class=OperationLogRoute, tags=["名单核验"])


@VerifyRouter.get("/ping", summary="插件探针", response_model=ResponseSchema[dict[str, Any]])
async def verify_ping_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
) -> JSONResponse:
    """探针接口：验证插件发现、权限码与统一响应包装是否生效。"""
    return SuccessResponse(
        data={"pong": True, "username": auth.user.username},
        msg="pong",
    )


@VerifyRouter.post(
    "/job",
    status_code=status.HTTP_201_CREATED,
    summary="创建核验作业",
    response_model=ResponseSchema[VerifyJobOutSchema],
)
async def create_verify_job_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    file: Annotated[UploadFile, File(description="名单文件（CSV/XLSX，≤10MB）")],
    name: Annotated[str | None, Form(description="作业名称，缺省取文件名")] = None,
    data_date: Annotated[date | None, Form(description="数据日期")] = None,
) -> JSONResponse:
    """上传名单并创建作业：首行表头需包含公司名称列，国家/辖区列可选。"""
    result: VerifyJobOutSchema = await VerifyService(auth, db).create_job(file=file, name=name, data_date=data_date)
    return SuccessResponse(data=result, msg="创建作业成功", status_code=status.HTTP_201_CREATED)


@VerifyRouter.get(
    "/job",
    summary="查询核验作业",
    response_model=ResponseSchema[PageResultSchema[VerifyJobOutSchema]],
)
async def get_verify_job_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[VerifyJobQueryParam, Query()],
) -> JSONResponse:
    """作业列表分页，支持按名称（模糊）、状态、数据日期筛选。"""
    result: PageResultSchema[VerifyJobOutSchema] = await VerifyService(auth, db).page_job(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result, msg="查询作业列表成功")


@VerifyRouter.get(
    "/job/{id}",
    summary="获取核验作业详情",
    response_model=ResponseSchema[VerifyJobOutSchema],
)
async def get_verify_job_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="作业ID", ge=1)],
) -> JSONResponse:
    """获取作业详情（不含行结果）。"""
    result: VerifyJobOutSchema = await VerifyService(auth, db).detail_job(id=id)
    return SuccessResponse(data=result, msg="获取作业详情成功")


@VerifyRouter.post(
    "/job/{id}/run",
    status_code=status.HTTP_202_ACCEPTED,
    summary="运行核验作业",
    response_model=ResponseSchema[VerifyJobOutSchema],
)
async def run_verify_job_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:run"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    background_tasks: BackgroundTasks,
    id: Annotated[int, Path(description="作业ID", ge=1)],
    data: Annotated[VerifyRunSchema, Body(description="运行参数")],
) -> JSONResponse:
    """立即返回 202 并将作业置为 RUNNING，规则执行器在后台逐行判定。"""
    result: VerifyJobOutSchema = await VerifyService(auth, db).run_job(id=id, mode=data.mode)
    background_tasks.add_task(execute_job, id)
    return SuccessResponse(data=result, msg="作业已开始运行", status_code=status.HTTP_202_ACCEPTED)


@VerifyRouter.post(
    "/job/{id}/cancel",
    summary="取消核验作业",
    response_model=ResponseSchema[VerifyJobOutSchema],
)
async def cancel_verify_job_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:cancel"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="作业ID", ge=1)],
) -> JSONResponse:
    """取消作业：PENDING 直接终态，RUNNING 置协作式取消标志。"""
    result: VerifyJobOutSchema = await VerifyService(auth, db).cancel_job(id=id)
    return SuccessResponse(data=result, msg="取消请求已受理")


@VerifyRouter.get(
    "/row",
    summary="查询核验行结果",
    response_model=ResponseSchema[PageResultSchema[VerifyRowOutSchema]],
)
async def get_verify_row_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[VerifyRowQueryParam, Query()],
) -> JSONResponse:
    """行结果分页，支持按作业、结论、原因码、公司名筛选。"""
    result: PageResultSchema[VerifyRowOutSchema] = await VerifyService(auth, db).page_rows(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result, msg="查询行结果成功")


@VerifyRouter.get(
    "/row/{id}/trace",
    summary="获取单行trace",
    response_model=ResponseSchema[list[VerifyTraceOutSchema]],
)
async def get_verify_row_trace_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="行结果ID", ge=1)],
) -> JSONResponse:
    """读取单行判定 trace，按 step_no 升序。"""
    result: list[VerifyTraceOutSchema] = await VerifyService(auth, db).row_trace(id=id)
    return SuccessResponse(data=result, msg="获取行trace成功")


@VerifyRouter.get("/job/{id}/events", summary="作业时间线(SSE)", response_class=EventSourceResponse)
async def verify_job_events_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    request: Request,
    id: Annotated[int, Path(description="作业ID", ge=1)],
) -> AsyncGenerator[ServerSentEvent, None]:
    """订阅指定作业的时间线事件；队列打满的慢消费者会被自动剔除（客户端重连）。"""
    queue: asyncio.Queue = asyncio.Queue(maxsize=SSE_QUEUE_MAX_SIZE)
    verify_stream_manager.connect(auth.user.id, queue, redis=getattr(request.app.state, "redis", None))
    try:
        while True:
            message = await queue.get()
            if message.get("job_id") != id:
                continue
            payload = {key: value for key, value in message.items() if key != "event"}
            yield ServerSentEvent(event=str(message.get("event", "message")), data=payload)
    finally:
        verify_stream_manager.disconnect(auth.user.id, queue)
