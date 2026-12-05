"""固定合成演示数据；不冒充GLEIF真实实体或真实模型效果。"""

from dataclasses import asdict

from app.plugin.module_verify.adapters.reference_data import DatasetMeta, ReferenceEntity
from app.plugin.module_verify.kernel.normalize import blocking_keys, normalize_name

ENTITIES = (
    ReferenceEntity("529900T8BM49AURSDO55", "Example Acme Limited", "US"),
    ReferenceEntity("5493001KJTIIGC8Y1R12", "Example Shared Limited", "US"),
    ReferenceEntity("815600F58F7382929F40", "Example Shared Company", "US"),
)
SAMPLES = {
    "auto": {"title": "唯一候选与完整证据", "input": {"name": "Example Acme Ltd", "country": "US"}, "expected": "AUTO"},
    "multi": {"title": "同名多候选", "input": {"name": "Example Shared Ltd", "country": "US"}, "expected": "MULTI"},
    "unable": {"title": "无候选证据", "input": {"name": "Unknown Example Entity", "country": "US"}, "expected": "UNABLE"},
    "agent": {"title": "困难名称增强（需要真实模型）", "input": {"name": "Examplx Acme Ltd", "country": "US"}, "expected": None},
    "agent-failure": {"title": "工具失败降级（合成注入）", "input": {"name": "Examplx Acme Ltd", "country": "US"}, "expected": None},
}


def list_samples() -> list[dict]:
    return [{"sample_id": key, "synthetic": True, **value} for key, value in SAMPLES.items()]


class SampleReferenceAdapter:
    """与真实参考适配器同契约的固定合成快照，所有样例经过同一执行链。"""

    def meta(self) -> DatasetMeta:
        return DatasetMeta(
            dataset_id="synthetic-demo-v2", name="显式合成演示快照", source="synthetic", version="demo-v2",
            checksum="synthetic-demo-v2", record_count=len(ENTITIES), indexed_count=len(ENTITIES),
            license="project-synthetic", jurisdictions=("US",), truth_source="synthetic_fixture",
            cdf_version=None, built_at="2026-12-05T00:00:00Z", quality_valid=True,
        )

    def search(self, name: str | None, country: str | None = None, limit: int = 200) -> list[ReferenceEntity]:
        query = normalize_name(name)
        if not query:
            return []
        exact = [entity for entity in ENTITIES if normalize_name(entity.name) == query]
        if exact:
            return exact[:limit]
        keys = blocking_keys(query)
        return [entity for entity in ENTITIES if any(normalize_name(entity.name).startswith(key) for key in keys)][:limit]

    def get_entity(self, lei: str) -> ReferenceEntity | None:
        return next((entity for entity in ENTITIES if entity.lei == lei), None)

    def snapshot(self) -> list[dict]:
        return [asdict(entity) for entity in ENTITIES]
