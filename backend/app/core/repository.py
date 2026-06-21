from datetime import datetime, timezone

from app.schemas.forge import ForgeRunDetail, ForgeStatus


class RunRepository:
    """MVP 内存仓库；PostgreSQL 模型已保留，后续可替换为持久化实现。"""

    def __init__(self):
        self._runs: dict[str, ForgeRunDetail] = {}

    def create_pending(self, run_id: str, domain: str, problem: str) -> ForgeRunDetail:
        detail = ForgeRunDetail(
            run_id=run_id,
            status=ForgeStatus.PENDING,
            input_domain=domain,
            input_problem=problem,
            created_at=datetime.now(timezone.utc),
        )
        self._runs[run_id] = detail
        return detail

    def save(self, detail: ForgeRunDetail) -> ForgeRunDetail:
        if detail.status in {ForgeStatus.COMPLETED, ForgeStatus.FAILED}:
            detail.completed_at = datetime.now(timezone.utc)
        existing = self._runs.get(detail.run_id)
        if existing and not detail.created_at:
            detail.created_at = existing.created_at
        self._runs[detail.run_id] = detail
        return detail

    def get(self, run_id: str) -> ForgeRunDetail | None:
        return self._runs.get(run_id)

    def list(self) -> list[ForgeRunDetail]:
        return sorted(
            self._runs.values(),
            key=lambda item: item.created_at or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )


run_repository = RunRepository()
