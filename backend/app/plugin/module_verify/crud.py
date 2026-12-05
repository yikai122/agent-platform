"""名单核验数据访问层：复用脚手架 ``CRUDBase``，不自行建连接池。"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_crud import CRUDBase
from app.core.base_schema import AuthSchema
from app.plugin.module_verify.model import (
    VerifyDatasetModel,
    VerifyJobModel,
    VerifyRowModel,
)
from app.plugin.module_verify.schema import (
    VerifyDatasetCreateSchema,
    VerifyJobCreateSchema,
    VerifyRowCreateSchema,
)


class VerifyJobCRUD(CRUDBase[VerifyJobModel, VerifyJobCreateSchema, VerifyJobCreateSchema]):
    """作业数据层。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=VerifyJobModel, auth=auth, db=db)

    async def count_verdicts(self, job_id: int) -> dict[str, int]:
        """统计作业内三档结论数量；无行时返回全 0。"""
        statement = (
            select(VerifyRowModel.verdict, func.count())
            .where(
                VerifyRowModel.job_id == job_id,
                VerifyRowModel.is_deleted.is_(False),
            )
            .group_by(VerifyRowModel.verdict)
        )
        rows = (await self.db.execute(statement)).all()
        counts = {"AUTO": 0, "MULTI": 0, "UNABLE": 0}
        for verdict, count in rows:
            if verdict in counts:
                counts[verdict] = int(count)
        return counts


class VerifyRowCRUD(CRUDBase[VerifyRowModel, VerifyRowCreateSchema, VerifyRowCreateSchema]):
    """行结果数据层。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=VerifyRowModel, auth=auth, db=db)


class VerifyDatasetCRUD(CRUDBase[VerifyDatasetModel, VerifyDatasetCreateSchema, VerifyDatasetCreateSchema]):
    """数据清单数据层。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=VerifyDatasetModel, auth=auth, db=db)
