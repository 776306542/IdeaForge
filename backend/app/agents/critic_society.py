import uuid
from app.llm.provider import get_llm
from app.agents.prompts import (
    ESSENCE_SYSTEM,
    FUSION_SYSTEM,
    HYPOTHESIS_SYSTEM,
    CRITIC_PROMPTS,
    CRITIC_WEIGHTS,
)
from app.schemas.forge import (
    ProblemEssence,
    MechanismGenome,
    FusedMechanism,
    InnovationHypothesis,
    CriticEvaluation,
    IdeaWithCritics,
)


class EssenceExtractor:
    async def extract(self, domain: str, problem: str, language: str = "zh") -> ProblemEssence:
        llm = get_llm()
        data = await llm.generate_json(
            ESSENCE_SYSTEM,
            f"用户领域: {domain}\n问题: {problem}\n输出语言: {language}\n\n抽取问题本质，忽略领域具体知识。",
            temperature=0.5,
        )
        return ProblemEssence(**data)


class MechanismAlchemist:
    async def fuse_and_mutate(
        self,
        mechanisms: list[MechanismGenome],
        essence: ProblemEssence,
        generation: int = 1,
        parent_feedback: list[str] | None = None,
        language: str = "zh",
    ) -> list[FusedMechanism]:
        llm = get_llm()
        mech_desc = "\n".join(
            f"- [{m.id}] {m.name} ({m.domain}): {', '.join(m.mechanism_steps)}"
            for m in mechanisms
        )
        feedback_ctx = ""
        if parent_feedback:
            feedback_ctx = f"\n上一轮批判意见（用于指导变异）:\n" + "\n".join(parent_feedback)

        data = await llm.generate_json(
            FUSION_SYSTEM,
            f"问题本质: {essence.abstract_pattern}\n"
            f"冲突: {essence.conflicts}\n"
            f"第 {generation} 代机制炼金\n"
            f"输出语言: {language}\n"
            f"可用机制:\n{mech_desc}{feedback_ctx}\n\n"
            f"生成至少 2 个融合/变异机制。执行 A+B, A+C, B+C 或冲突融合。",
            temperature=0.9,
        )

        results = []
        for item in data.get("new_mechanisms", []):
            results.append(FusedMechanism(
                id=f"fused_{uuid.uuid4().hex[:8]}",
                name=item.get("name", "未命名机制"),
                source_domains=list({m.domain for m in mechanisms if m.id in item.get("source_ids", [])}),
                source_mechanism_ids=item.get("source_ids", []),
                fusion_type=item.get("fusion_type", "fusion"),
                mutation_ops=item.get("mutation_ops", []),
                mechanism_steps=item.get("mechanism_steps", []),
                conflict_resolved=item.get("conflict_resolved"),
                description=item.get("description", ""),
            ))
        return results


class HypothesisGenerator:
    async def generate(
        self,
        fused: list[FusedMechanism],
        domain: str,
        problem: str,
        source_domains: list[str],
        generation: int = 1,
        language: str = "zh",
    ) -> list[InnovationHypothesis]:
        llm = get_llm()
        fused_desc = "\n".join(
            f"- [{f.id}] {f.name}: {' → '.join(f.mechanism_steps)}"
            for f in fused
        )
        data = await llm.generate_json(
            HYPOTHESIS_SYSTEM,
            f"原始领域: {domain}\n原始问题: {problem}\n"
            f"来源领域: {', '.join(source_domains)}\n"
            f"第 {generation} 代\n"
            f"输出语言: {language}\n"
            f"新机制:\n{fused_desc}\n\n"
            f"为每个机制生成一个创新假设。",
            temperature=0.85,
        )

        results = []
        fused_list = list(fused)
        for i, item in enumerate(data.get("ideas", [])):
            fid = fused_list[i].id if i < len(fused_list) else ""
            results.append(InnovationHypothesis(
                id=f"idea_{uuid.uuid4().hex[:8]}",
                idea_name=item.get("idea_name", ""),
                core_mechanism=item.get("core_mechanism", ""),
                source_domains=source_domains,
                innovation_path=item.get("innovation_path", ""),
                expected_value=item.get("expected_value", ""),
                potential_risk=item.get("potential_risk", ""),
                fused_mechanism_id=fid,
                generation=generation,
            ))
        return results


class CriticSociety:
    async def evaluate_all(self, hypothesis: InnovationHypothesis, language: str = "zh") -> list[CriticEvaluation]:
        llm = get_llm()
        evaluations = []
        idea_desc = (
            f"假设: {hypothesis.idea_name}\n"
            f"核心机制: {hypothesis.core_mechanism}\n"
            f"创新路径: {hypothesis.innovation_path}\n"
            f"预期价值: {hypothesis.expected_value}\n"
            f"潜在风险: {hypothesis.potential_risk}"
        )

        for role, system_prompt in CRITIC_PROMPTS.items():
            data = await llm.generate_json(
                system_prompt,
                f"{idea_desc}\n\n输出语言: {language}",
                temperature=0.6,
            )
            evaluations.append(CriticEvaluation(
                agent_role=role,
                score=float(data.get("score", 5.0)),
                feedback=data.get("feedback", ""),
                suggestions=data.get("suggestions", []),
            ))
        return evaluations

    @staticmethod
    def composite_score(evaluations: list[CriticEvaluation]) -> float:
        total = 0.0
        for ev in evaluations:
            weight = CRITIC_WEIGHTS.get(ev.agent_role, 0.2)
            total += ev.score * weight
        return round(total, 2)

    async def evaluate_ideas(self, ideas: list[InnovationHypothesis], language: str = "zh") -> list[IdeaWithCritics]:
        results = []
        for idea in ideas:
            evals = await self.evaluate_all(idea, language=language)
            score = self.composite_score(evals)
            idea.fitness_score = score
            results.append(IdeaWithCritics(
                hypothesis=idea,
                evaluations=evals,
                composite_score=score,
            ))
        return results
