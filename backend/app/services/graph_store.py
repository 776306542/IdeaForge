from neo4j import AsyncGraphDatabase

from app.config import get_settings
from app.schemas.forge import FusedMechanism, InnovationHypothesis, MechanismGenome


class MechanismGraphStore:
    def __init__(self):
        self.settings = get_settings()
        self.driver = None
        if self.settings.neo4j_enabled:
            self.driver = AsyncGraphDatabase.driver(
                self.settings.neo4j_uri,
                auth=(self.settings.neo4j_user, self.settings.neo4j_password),
            )

    async def close(self) -> None:
        if self.driver:
            await self.driver.close()

    async def upsert_genomes(self, genomes: list[MechanismGenome]) -> None:
        if not self.driver:
            return
        async with self.driver.session() as session:
            for genome in genomes:
                await session.run(
                    """
                    MERGE (d:Domain {name: $domain})
                    MERGE (m:Mechanism {id: $id})
                    SET m.name = $name,
                        m.tags = $tags,
                        m.conflict_tags = $conflict_tags,
                        m.transferability = $transferability
                    MERGE (d)-[:HAS_MECHANISM]->(m)
                    """,
                    domain=genome.domain,
                    id=genome.id,
                    name=genome.name,
                    tags=genome.mechanism_tags,
                    conflict_tags=genome.conflict_tags,
                    transferability=genome.transferability_score,
                )

    async def record_fusion(self, fused: FusedMechanism) -> None:
        if not self.driver:
            return
        async with self.driver.session() as session:
            await session.run(
                """
                MERGE (f:Mechanism {id: $id})
                SET f.name = $name,
                    f.fusion_type = $fusion_type,
                    f.steps = $steps,
                    f.mutation_ops = $mutation_ops
                WITH f
                UNWIND $source_ids AS sid
                MATCH (s:Mechanism {id: sid})
                MERGE (f)-[:FUSED_FROM]->(s)
                """,
                id=fused.id,
                name=fused.name,
                fusion_type=fused.fusion_type,
                steps=fused.mechanism_steps,
                mutation_ops=fused.mutation_ops,
                source_ids=fused.source_mechanism_ids,
            )

    async def record_idea(self, idea: InnovationHypothesis) -> None:
        if not self.driver:
            return
        async with self.driver.session() as session:
            await session.run(
                """
                MERGE (i:Idea {id: $id})
                SET i.name = $name,
                    i.score = $score,
                    i.generation = $generation,
                    i.expected_value = $expected_value
                WITH i
                MATCH (m:Mechanism {id: $mechanism_id})
                MERGE (m)-[:TRANSFERRED_TO]->(i)
                """,
                id=idea.id,
                name=idea.idea_name,
                score=idea.fitness_score,
                generation=idea.generation,
                expected_value=idea.expected_value,
                mechanism_id=idea.fused_mechanism_id,
            )
