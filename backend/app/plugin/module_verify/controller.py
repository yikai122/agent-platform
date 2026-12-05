"""名单核验插件控制器（M1 探针 + M3 作业/行查询）。

自动发现规则：``app/plugin/module_verify/controller.py`` 顶层 ``APIRouter`` 实例
会被挂载到 ``/verify`` 前缀下，因此 ``/job`` 实际路径为 ``/verify/job``，
对外完整路径为 ``/api/v1/verify/job``。
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, Path, Query, Security, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute
from app.plugin.module_verify.schema import (
    VerifyJobDetailOutSchema,
    VerifyJobOutSchema,
    VerifyJobQueryParam,
    VerifyRowOutSchema,
    VerifyRowQueryParam,
)
from app.plugin.module_verify.service import VerifyJobService

VerifyRouter = APIRouter(route_class=OperationLogRoute, tags=["名单核验"])


@VerifyRouter.get("/ping", summary="插件探针", response_model=ResponseSchema[dict[str, Any]])
async def verify_ping_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
) -> JSONResponse:
    """探针接口：验证插件发现、权限码与统一响应包装是否生效。"""
    return SuccessResponse(
        data={"pong": True, "username": auth.user.username},
        msg="探针正常",
    )


@VerifyRouter.post("/job", summary="导入名单并创建作业", status_code=status.HTTP_201_CREATED, response_model=ResponseSchema[VerifyJobOutSchema])
async def create_job_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    file: Annotated[UploadFile, File(description="CSV/XLSX 名单文件，需含公司名称列")],
    name: Annotated[str | None, Form(description="作业名称，缺省取文件名")] = None,
) -> JSONResponse:
    """上传名单，同步完成词法判定并落作业、行结果与规则 trace。"""
    result: VerifyJobOutSchema = await VerifyJobService(auth, db).create(file=file, name=name)
    return SuccessResponse(data=result, msg="作业创建成功")


@VerifyRouter.get("/job", summary="查询作业列表", response_model=ResponseSchema[PageResultSchema[VerifyJobOutSchema]])
async def get_job_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[VerifyJobQueryParam, Query()],
    db: Annotated[AsyncSession, Depends(db_getter)],
) -> JSONResponse:
    result: PageResultSchema[VerifyJobOutSchema] = await VerifyJobService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result, msg="查询作业列表成功")


@VerifyRouter.get("/job/{id}", summary="获取作业详情", response_model=ResponseSchema[VerifyJobDetailOutSchema])
async def get_job_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="作业ID", ge=1)],
) -> JSONResponse:
    result: VerifyJobDetailOutSchema = await VerifyJobService(auth, db).detail(id=id)
    return SuccessResponse(data=result, msg="获取作业详情成功")


@VerifyRouter.get("/row", summary="查询作业行结果", response_model=ResponseSchema[PageResultSchema[VerifyRowOutSchema]])
async def get_row_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[VerifyRowQueryParam, Query()],
    db: Annotated[AsyncSession, Depends(db_getter)],
) -> JSONResponse:
    result: PageResultSchema[VerifyRowOutSchema] = await VerifyJobService(auth, db).row_page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result, msg="查询行结果成功")
