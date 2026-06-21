from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class ForgeStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    STAGE_1 = "stage_1_essence"
    STAGE_2 = "stage_2_domain_jump"
    STAGE_3 = "stage_3_mechanism_extract"
    STAGE_4 = "stage_4_alchemy"
    STAGE_5 = "stage_5_hypothesis"
    STAGE_6 = "stage_6_critic"
    STAGE_7 = "stage_7_evolution"
    COMPLETED = "completed"
    FAILED = "failed"


class ProblemInput(BaseModel):
    domain: str = Field(..., description="用户领域，如：医学")
    problem: str = Field(..., description="待解决问题，如：癌症早筛")


class ProblemEssence(BaseModel):
    objects: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    failure_modes: list[str] = Field(default_factory=list)
    abstract_pattern: str = Field(default="", description="高噪声环境中的弱异常发现问题模式")


class MechanismGenome(BaseModel):
    id: str
    name: str
    domain: str
    problem_solved: str
    mechanism_steps: list[str] = Field(default_factory=list)
    mechanism_tags: list[str] = Field(default_factory=list)
    conflict_tags: list[str] = Field(default_factory=list)
    transferability_score: float = 0.5
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class DomainInfo(BaseModel):
    domain: str
    mechanisms: list[str] = Field(default_factory=list)
    distance_from_user: float = 0.0
    mechanism_similarity: float = 0.0
    jump_score: float = 0.0


class FusedMechanism(BaseModel):
    id: str
    name: str
    source_domains: list[str] = Field(default_factory=list)
    source_mechanism_ids: list[str] = Field(default_factory=list)
    fusion_type: str = Field(default="fusion", description="fusion|conflict|mutation")
    mutation_ops: list[str] = Field(default_factory=list)
    mechanism_steps: list[str] = Field(default_factory=list)
    conflict_resolved: Optional[str] = None
    description: str = ""


class InnovationHypothesis(BaseModel):
    id: str
    idea_name: str
    core_mechanism: str
    source_domains: list[str] = Field(default_factory=list)
    innovation_path: str
    expected_value: str
    potential_risk: str
    fused_mechanism_id: str = ""
    generation: int = 1
    fitness_score: float = 0.0


class CriticEvaluation(BaseModel):
    agent_role: str
    score: float = Field(ge=0, le=10)
    feedback: str
    suggestions: list[str] = Field(default_factory=list)


class IdeaWithCritics(BaseModel):
    hypothesis: InnovationHypothesis
    evaluations: list[CriticEvaluation] = Field(default_factory=list)
    composite_score: float = 0.0


class EvolutionGeneration(BaseModel):
    generation: int
    ideas: list[IdeaWithCritics] = Field(default_factory=list)
    survivors: list[str] = Field(default_factory=list, description="Top-K idea IDs")


class ForgeRunRequest(BaseModel):
    domain: str
    problem: str
    max_generations: Optional[int] = None
    top_k: Optional[int] = None
    language: str = Field(default="zh", description="zh|en")


class ForgeRunResponse(BaseModel):
    run_id: str
    status: ForgeStatus
    message: str = ""


class ForgeRunDetail(BaseModel):
    run_id: str
    status: ForgeStatus
    input_domain: str
    input_problem: str
    problem_essence: Optional[ProblemEssence] = None
    jumped_domains: list[DomainInfo] = Field(default_factory=list)
    extracted_mechanisms: list[MechanismGenome] = Field(default_factory=list)
    fused_mechanisms: list[FusedMechanism] = Field(default_factory=list)
    generations: list[EvolutionGeneration] = Field(default_factory=list)
    final_ideas: list[IdeaWithCritics] = Field(default_factory=list)
    current_stage: str = ""
    current_generation: int = 0
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class StageEvent(BaseModel):
    run_id: str
    stage: str
    generation: int = 0
    message: str
    data: Optional[dict] = None
