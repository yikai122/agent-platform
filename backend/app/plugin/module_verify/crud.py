"""运行资源数据层：复用脚手架会话与CRUD基础，显式限制所有者。"""

from sqlalchemy import func, select

from app.common.enums import RET
from app.core.base_crud import CRUDBase
from app.core.exceptions import CustomException
from app.plugin.module_verify.model import VerifyDecisionModel, VerifyJobModel, VerifyRowModel, VerifyTraceModel
from app.plugin.module_verify.schema import RunCreateSchema

CONTRACT_VERSION = "runs-v2"


class VerifyRunCRUD(CRUDBase[VerifyJobModel, RunCreateSchema, RunCreateSchema]):
    def __init__(self, auth, db):
        super().__init__(model=VerifyJobModel, auth=auth, db=db)
        self.session = db
        self.owner_id = auth.user.id

    def owned(self):
        return select(VerifyJobModel).where(VerifyJobModel.created_id == self.owner_id,
                                          VerifyJobModel.contract_version == CONTRACT_VERSION,
                                          VerifyJobModel.is_deleted.is_(False))

    async def owned_run(self, run_id: str) -> VerifyJobModel:
        job = await self.session.scalar(self.owned().where(VerifyJobModel.uuid == run_id))
        if job is None:
            raise CustomException(msg="核验运行不存在", code=RET.NOT_FOUND.code)
        return job

    async def list_runs(self, page_no: int, page_size: int, status: str | None):
        statement = self.owned()
        if status:
            statement = statement.where(VerifyJobModel.status == status)
        total = await self.session.scalar(select(func.count()).select_from(statement.subquery()))
        jobs = list((await self.session.scalars(statement.order_by(VerifyJobModel.id.desc()).offset((page_no - 1) * page_size).limit(page_size))).all())
        return jobs, total

    async def row(self, job_id: int):
        return await self.session.scalar(select(VerifyRowModel).where(VerifyRowModel.job_id == job_id, VerifyRowModel.is_deleted.is_(False)))

    async def reviews(self, job_id: int):
        return list((await self.session.scalars(select(VerifyDecisionModel).join(
            VerifyRowModel, VerifyRowModel.id == VerifyDecisionModel.row_id,
        ).where(VerifyRowModel.job_id == job_id).order_by(VerifyDecisionModel.id.desc()))).all())

    async def traces(self, job_id: int):
        return list((await self.session.scalars(select(VerifyTraceModel).where(
            VerifyTraceModel.job_id == job_id,
        ).order_by(VerifyTraceModel.step_no))).all())
