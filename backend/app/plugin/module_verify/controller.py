"""核验run资源：借鉴AgentOS提交/查询分离，沿用脚手架信封和权限。"""

from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Path, Query, Security
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute
from app.plugin.module_verify.executor import verify_lifespan
from app.plugin.module_verify.samples import list_samples
from app.plugin.module_verify.schema import ReviewCreateSchema, RunCreateSchema, RunOutSchema, RunQueryParam
from app.plugin.module_verify.service import VerifyRunService

VerifyRouter = APIRouter(route_class=OperationLogRoute, tags=["名单核验"], lifespan=verify_lifespan)
DB = Annotated[AsyncSession, Depends(db_getter)]
RunID = Annotated[str, Path(min_length=1, max_length=64, pattern=r"^[0-9a-fA-F-]+$")]
ReadAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:query"]))]
CreateAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:job:create"]))]
TraceAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:trace:query"]))]
ReplayAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:trace:replay"]))]
ReviewAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:decision:create"]))]
ReadReviewAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:decision:query"]))]
EvaluationAuth = Annotated[AuthSchema, Security(AuthPermission(["module_verify:evaluation:query"]))]


@VerifyRouter.post("/runs", summary="创建单条核验运行", response_model=ResponseSchema[RunOutSchema])
async def create_run_controller(auth: CreateAuth, db: DB, data: Annotated[RunCreateSchema, Body()]) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).create(data), msg="核验已入队")


@VerifyRouter.get("/runs", summary="查询核验运行", response_model=ResponseSchema[PageResultSchema[RunOutSchema]])
async def list_runs_controller(auth: ReadAuth, db: DB, page: Annotated[PaginationQueryParam, Depends()], search: Annotated[RunQueryParam, Query()]) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).page(page.page_no, page.page_size, search.status))


@VerifyRouter.get("/runs/{run_id}", summary="核验运行详情", response_model=ResponseSchema[RunOutSchema])
async def get_run_controller(auth: ReadAuth, db: DB, run_id: RunID) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).detail(run_id))


@VerifyRouter.post("/runs/{run_id}/retry", summary="显式重试失败运行", response_model=ResponseSchema[RunOutSchema])
async def retry_run_controller(auth: CreateAuth, db: DB, run_id: RunID) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).retry(run_id), msg="重试已入队")


@VerifyRouter.get("/runs/{run_id}/trace", summary="查询脱敏Trace", response_model=ResponseSchema[dict[str, Any]])
async def trace_controller(auth: TraceAuth, db: DB, run_id: RunID) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).trace(run_id))


@VerifyRouter.post("/runs/{run_id}/replay", summary="只读静态回放", response_model=ResponseSchema[dict[str, Any]])
async def replay_controller(auth: ReplayAuth, db: DB, run_id: RunID) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).replay(run_id))


@VerifyRouter.get("/runs/{run_id}/reviews", summary="查询人工改判记录", response_model=ResponseSchema[list[dict[str, Any]]])
async def list_reviews_controller(auth: ReadReviewAuth, db: DB, run_id: RunID) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).reviews(run_id))


@VerifyRouter.post("/runs/{run_id}/reviews", summary="追加人工改判", response_model=ResponseSchema[dict[str, Any]])
async def review_controller(auth: ReviewAuth, db: DB, run_id: RunID, data: Annotated[ReviewCreateSchema, Body()]) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).review(run_id, data))


@VerifyRouter.get("/samples", summary="查询固定合成样例", response_model=ResponseSchema[list[dict[str, Any]]])
async def samples_controller(auth: ReadAuth) -> JSONResponse:
    return SuccessResponse(data=list_samples())


@VerifyRouter.get("/evaluations", summary="查询评测摘要", response_model=ResponseSchema[list[dict[str, Any]]])
async def evaluations_controller(auth: EvaluationAuth, db: DB) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).evaluations())


@VerifyRouter.get("/evaluations/{report_id}", summary="查询版本化评测", response_model=ResponseSchema[dict[str, Any]])
async def evaluation_controller(auth: EvaluationAuth, db: DB, report_id: Annotated[str, Path(min_length=1, max_length=64)]) -> JSONResponse:
    return SuccessResponse(data=await VerifyRunService(auth, db).evaluations(report_id))
