import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.core.repository import run_repository
from app.llm.provider import LLMConfigurationError, LLMConnectionError, get_llm
from app.schemas.forge import ForgeRunDetail, ForgeRunRequest, ForgeRunResponse, ForgeStatus
from app.services.mechanism_library import get_mechanism_library
from app.workflows.forge_workflow import IdeaForgeOrchestrator

router = APIRouter(prefix="/forge", tags=["forge"])


async def ensure_llm_available() -> None:
    try:
        await get_llm().test_connection()
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


async def execute_forge_run(run_id: str, request: ForgeRunRequest) -> None:
    orchestrator = IdeaForgeOrchestrator()
    detail = await orchestrator.run(
        run_id=run_id,
        domain=request.domain,
        problem=request.problem,
        max_generations=request.max_generations,
        top_k=request.top_k,
        language=request.language,
    )
    run_repository.save(detail)


@router.post("/run", response_model=ForgeRunResponse)
async def run_forge(request: ForgeRunRequest, background_tasks: BackgroundTasks) -> ForgeRunResponse:
    await ensure_llm_available()
    run_id = f"run_{uuid.uuid4().hex[:10]}"
    run_repository.create_pending(run_id, request.domain, request.problem)
    background_tasks.add_task(execute_forge_run, run_id, request)
    return ForgeRunResponse(
        run_id=run_id,
        status=ForgeStatus.PENDING,
        message="IdeaForge 已开始锻造创新假设；这不是问答，而是跨域机制碰撞。",
    )


@router.post("/run-sync", response_model=ForgeRunDetail)
async def run_forge_sync(request: ForgeRunRequest) -> ForgeRunDetail:
    await ensure_llm_available()
    run_id = f"run_{uuid.uuid4().hex[:10]}"
    run_repository.create_pending(run_id, request.domain, request.problem)
    detail = await IdeaForgeOrchestrator().run(
        run_id=run_id,
        domain=request.domain,
        problem=request.problem,
        max_generations=request.max_generations,
        top_k=request.top_k,
        language=request.language,
    )
    return run_repository.save(detail)


@router.get("/llm/test")
async def test_llm_api():
    try:
        return await get_llm().test_connection()
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/runs", response_model=list[ForgeRunDetail])
async def list_runs() -> list[ForgeRunDetail]:
    return run_repository.list()


@router.get("/runs/{run_id}", response_model=ForgeRunDetail)
async def get_run(run_id: str) -> ForgeRunDetail:
    detail = run_repository.get(run_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Forge run not found")
    return detail


@router.get("/domains")
async def list_domains():
    return get_mechanism_library().all_domains()


@router.get("/mechanisms")
async def list_mechanisms():
    library = get_mechanism_library()
    domains = [domain.domain for domain in library.all_domains()]
    return library.get_by_domains(domains)
