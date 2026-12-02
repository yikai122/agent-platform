"""名单核验数据访问层（M2/M3）。

只封装 verify_* 表的读写，不承载业务规则；业务与事务在 service.py。
"""

from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_crud import CRUDBase
from app.core.base_schema import AuthSchema

from .model import VerifyJobModel, VerifyRowModel, VerifyTraceModel
from .schema import VerifyJobCreateSchema, VerifyJobUpdateSchema


class VerifyJobCRUD(CRUDBase[VerifyJobModel, VerifyJobCreateSchema, VerifyJobUpdateSchema]):
    """作业数据层。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=VerifyJobModel, auth=auth, db=db)


class VerifyRowCRUD(CRUDBase[VerifyRowModel, BaseModel, BaseModel]):
    """行结果数据层。

    行结果由导入批次一次性写入，这里只补充批量方法；
    单行更新（判定回填）沿用基类 ``update``。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=VerifyRowModel, auth=auth, db=db)

    async def create_bulk(self, rows: list[dict[str, Any]]) -> None:
        """批量写入行结果。

        导入文件行数受上限约束（≤1 万），一次性 add_all 的内存与 SQL 开销可控。
        """
        if not rows:
            return
        self.db.add_all([VerifyRowModel(**row) for row in rows])
        await self.db.flush()


class VerifyTraceCRUD(CRUDBase[VerifyTraceModel, BaseModel, BaseModel]):
    """单行 trace 数据层。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=VerifyTraceModel, auth=auth, db=db)

    async def list_by_row(self, row_id: int) -> list[VerifyTraceModel]:
        """按行读取 trace，step_no 升序（replay 顺序）。"""
        return list(
            await self.get_list(
                search={"row_id": row_id},
                order_by=[{"step_no": "asc"}],
            )
        )
