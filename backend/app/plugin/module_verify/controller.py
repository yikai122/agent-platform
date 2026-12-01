"""名单核验插件控制器（M1 探针）。

自动发现规则：``app/plugin/module_verify/controller.py`` 顶层 ``APIRouter`` 实例
会被挂载到 ``/verify`` 前缀下，因此这里的 ``/ping`` 实际路径为 ``/verify/ping``。
"""

from typing import Annotated, Any

from fastapi import APIRouter, Security
from fastapi.responses import JSONResponse

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema
from app.core.dependencies import AuthPermission
from app.core.router_class import OperationLogRoute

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
