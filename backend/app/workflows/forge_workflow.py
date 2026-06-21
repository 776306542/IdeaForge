from typing import TypedDict

try:
    from langgraph.graph import END, StateGraph
except Exception:  # pragma: no cover - allows running the pure orchestrator without langgraph installed
    END = "__end__"
    StateGraph = None

from app.agents.critic_society import (
    CriticSociety,
    EssenceExtractor,
    HypothesisGenerator,
    MechanismAlchemist,
)
from app.config import get_settings
from app.schemas.forge import (
    DomainInfo,
    EvolutionGeneration,
    ForgeRunDetail,
    ForgeStatus,
    FusedMechanism,
    IdeaWithCritics,
    MechanismGenome,
    ProblemEssence,
)
from app.services.mechanism_library import get_mechanism_library


class ForgeState(TypedDict, total=False):
    run_id: str
    domain: str
    problem: str
    language: str
    status: str
    current_stage: str
    current_generation: int
    max_generations: int
    top_k: int
    problem_essence: ProblemEssence
    jumped_domains: list[DomainInfo]
    extracted_mechanisms: list[MechanismGenome]
    fused_mechanisms: list[FusedMechanism]
    generations: list[EvolutionGeneration]
    final_ideas: list[IdeaWithCritics]
    parent_feedback: list[str]
    error: str


class IdeaForgeOrchestrator:
    def __init__(self):
        self.settings = get_settings()
        self.library = get_mechanism_library()
        self.essence_agent = EssenceExtractor()
        self.alchemist = MechanismAlchemist()
        self.hypothesis_agent = HypothesisGenerator()
        self.critic_society = CriticSociety()

    async def run(
        self,
        run_id: str,
        domain: str,
        problem: str,
        max_generations: int | None = None,
        top_k: int | None = None,
        language: str = "zh",
    ) -> ForgeRunDetail:
        state: ForgeState = {
            "run_id": run_id,
            "domain": domain,
            "problem": problem,
            "language": language,
            "status": ForgeStatus.RUNNING.value,
            "current_stage": "initialized",
            "current_generation": 0,
            "max_generations": max_generations or self.settings.max_generations,
            "top_k": top_k or self.settings.top_k_ideas,
            "generations": [],
            "fused_mechanisms": [],
            "parent_feedback": [],
        }

        try:
            state = await self.stage_1_problem_essence(state)
            state = await self.stage_2_random_domain_jump(state)
            state = await self.stage_3_mechanism_extract(state)

            for generation in range(1, state["max_generations"] + 1):
                state["current_generation"] = generation
                state = await self.stage_4_mechanism_alchemy(state)
                state = await self.stage_5_hypothesis_generation(state)
                state = await self.stage_6_critic_society(state)
                state = await self.stage_7_evolution_selection(state)

            state["status"] = ForgeStatus.COMPLETED.value
            state["current_stage"] = "completed"
        except Exception as exc:
            state["status"] = ForgeStatus.FAILED.value
            state["current_stage"] = "failed"
            state["error"] = str(exc)

        return self._to_detail(state)

    async def stage_1_problem_essence(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_1.value
        state["current_stage"] = "Stage 1: Problem Essence"
        essence = await self.essence_agent.extract(state["domain"], state["problem"], state.get("language", "zh"))
        state["problem_essence"] = essence
        return state

    async def stage_2_random_domain_jump(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_2.value
        state["current_stage"] = "Stage 2: Random Distant Domain Jump"
        state["jumped_domains"] = self.library.select_random_distant_domains(
            state["domain"],
            state["problem_essence"],
        )
        return state

    async def stage_3_mechanism_extract(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_3.value
        state["current_stage"] = "Stage 3: Mechanism Transfer"
        domains = [item.domain for item in state["jumped_domains"]]
        state["extracted_mechanisms"] = self.library.get_by_domains(domains)
        return state

    async def stage_4_mechanism_alchemy(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_4.value
        state["current_stage"] = "Stage 4: Mechanism Fusion + Mutation"
        fused = await self.alchemist.fuse_and_mutate(
            state["extracted_mechanisms"],
            state["problem_essence"],
            generation=state["current_generation"],
            parent_feedback=state.get("parent_feedback", []),
            language=state.get("language", "zh"),
        )
        state.setdefault("fused_mechanisms", []).extend(fused)
        state["_current_fused"] = fused
        return state

    async def stage_5_hypothesis_generation(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_5.value
        state["current_stage"] = "Stage 5: Innovation Hypothesis Generation"
        source_domains = [item.domain for item in state["jumped_domains"]]
        ideas = await self.hypothesis_agent.generate(
            state.get("_current_fused", []),
            state["domain"],
            state["problem"],
            source_domains,
            generation=state["current_generation"],
            language=state.get("language", "zh"),
        )
        state["_current_ideas"] = ideas
        return state

    async def stage_6_critic_society(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_6.value
        state["current_stage"] = "Stage 6: Critic Society"
        evaluated = await self.critic_society.evaluate_ideas(
            state.get("_current_ideas", []),
            language=state.get("language", "zh"),
        )
        state["_current_evaluated"] = evaluated
        return state

    async def stage_7_evolution_selection(self, state: ForgeState) -> ForgeState:
        state["status"] = ForgeStatus.STAGE_7.value
        state["current_stage"] = "Stage 7: Evolution Selection"
        evaluated = sorted(
            state.get("_current_evaluated", []),
            key=lambda item: item.composite_score,
            reverse=True,
        )
        survivors = evaluated[: state["top_k"]]
        state.setdefault("generations", []).append(
            EvolutionGeneration(
                generation=state["current_generation"],
                ideas=evaluated,
                survivors=[item.hypothesis.id for item in survivors],
            )
        )
        state["final_ideas"] = survivors
        state["parent_feedback"] = self._collect_feedback(survivors)
        return state

    @staticmethod
    def _collect_feedback(ideas: list[IdeaWithCritics]) -> list[str]:
        feedback: list[str] = []
        for idea in ideas:
            for evaluation in idea.evaluations:
                if evaluation.suggestions:
                    feedback.extend(evaluation.suggestions[:2])
                elif evaluation.feedback:
                    feedback.append(evaluation.feedback)
        return feedback[:12]

    @staticmethod
    def _to_detail(state: ForgeState) -> ForgeRunDetail:
        return ForgeRunDetail(
            run_id=state["run_id"],
            status=ForgeStatus(state["status"]),
            input_domain=state["domain"],
            input_problem=state["problem"],
            problem_essence=state.get("problem_essence"),
            jumped_domains=state.get("jumped_domains", []),
            extracted_mechanisms=state.get("extracted_mechanisms", []),
            fused_mechanisms=state.get("fused_mechanisms", []),
            generations=state.get("generations", []),
            final_ideas=state.get("final_ideas", []),
            current_stage=state.get("current_stage", ""),
            current_generation=state.get("current_generation", 0),
            error=state.get("error"),
        )


def build_langgraph():
    """提供 LangGraph 结构定义，MVP 运行时使用上面的显式编排以便支持进化循环。"""
    if StateGraph is None:
        return None

    graph = StateGraph(ForgeState)
    orchestrator = IdeaForgeOrchestrator()
    graph.add_node("problem_essence", orchestrator.stage_1_problem_essence)
    graph.add_node("random_domain_jump", orchestrator.stage_2_random_domain_jump)
    graph.add_node("mechanism_extract", orchestrator.stage_3_mechanism_extract)
    graph.add_node("alchemy", orchestrator.stage_4_mechanism_alchemy)
    graph.add_node("hypothesis", orchestrator.stage_5_hypothesis_generation)
    graph.add_node("critic", orchestrator.stage_6_critic_society)
    graph.add_node("evolution", orchestrator.stage_7_evolution_selection)

    graph.set_entry_point("problem_essence")
    graph.add_edge("problem_essence", "random_domain_jump")
    graph.add_edge("random_domain_jump", "mechanism_extract")
    graph.add_edge("mechanism_extract", "alchemy")
    graph.add_edge("alchemy", "hypothesis")
    graph.add_edge("hypothesis", "critic")
    graph.add_edge("critic", "evolution")
    graph.add_edge("evolution", END)
    return graph.compile()
