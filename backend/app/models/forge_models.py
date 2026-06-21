from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ForgeRunORM(Base):
    __tablename__ = "forge_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    input_domain: Mapped[str] = mapped_column(String(128), index=True)
    input_problem: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(64), index=True)
    current_stage: Mapped[str] = mapped_column(String(128), default="")
    current_generation: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    ideas: Mapped[list["InnovationHypothesisORM"]] = relationship(back_populates="run")


class MechanismGenomeORM(Base):
    __tablename__ = "mechanism_genomes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    domain: Mapped[str] = mapped_column(String(128), index=True)
    problem_solved: Mapped[str] = mapped_column(Text)
    mechanism_steps: Mapped[list] = mapped_column(JSONB, default=list)
    mechanism_tags: Mapped[list] = mapped_column(JSONB, default=list)
    conflict_tags: Mapped[list] = mapped_column(JSONB, default=list)
    transferability_score: Mapped[float] = mapped_column(Float, default=0.5)
    inputs: Mapped[list] = mapped_column(JSONB, default=list)
    outputs: Mapped[list] = mapped_column(JSONB, default=list)
    constraints: Mapped[list] = mapped_column(JSONB, default=list)


class FusedMechanismORM(Base):
    __tablename__ = "fused_mechanisms"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey("forge_runs.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    generation: Mapped[int] = mapped_column(Integer, default=1)
    source_domains: Mapped[list] = mapped_column(JSONB, default=list)
    source_mechanism_ids: Mapped[list] = mapped_column(JSONB, default=list)
    fusion_type: Mapped[str] = mapped_column(String(64))
    mutation_ops: Mapped[list] = mapped_column(JSONB, default=list)
    mechanism_steps: Mapped[list] = mapped_column(JSONB, default=list)
    conflict_resolved: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")


class InnovationHypothesisORM(Base):
    __tablename__ = "innovation_hypotheses"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey("forge_runs.id"), index=True)
    fused_mechanism_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idea_name: Mapped[str] = mapped_column(String(255), index=True)
    core_mechanism: Mapped[str] = mapped_column(Text)
    source_domains: Mapped[list] = mapped_column(JSONB, default=list)
    innovation_path: Mapped[str] = mapped_column(Text)
    expected_value: Mapped[str] = mapped_column(Text)
    potential_risk: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(Integer, default=1)
    fitness_score: Mapped[float] = mapped_column(Float, default=0)

    run: Mapped[ForgeRunORM] = relationship(back_populates="ideas")


class CriticEvaluationORM(Base):
    __tablename__ = "critic_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    idea_id: Mapped[str] = mapped_column(String(64), ForeignKey("innovation_hypotheses.id"), index=True)
    agent_role: Mapped[str] = mapped_column(String(64))
    score: Mapped[float] = mapped_column(Float)
    feedback: Mapped[str] = mapped_column(Text)
    suggestions: Mapped[list] = mapped_column(JSONB, default=list)
