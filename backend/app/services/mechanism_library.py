import json
import math
import random
from collections import defaultdict
from pathlib import Path

from app.config import get_settings
from app.schemas.forge import DomainInfo, MechanismGenome, ProblemEssence


DOMAIN_SPACE = [
    "医学",
    "金融",
    "雷达",
    "蚁群",
    "生态",
    "天文",
    "交通",
    "供应链",
    "建筑",
    "网络安全",
    "游戏",
    "材料科学",
    "军事侦察",
    "社会传播",
    "语言演化",
    "港口物流",
]

DOMAIN_DISTANCE_HINTS: dict[tuple[str, str], float] = {
    ("医学", "雷达"): 0.91,
    ("医学", "蚁群"): 0.96,
    ("医学", "港口物流"): 0.93,
    ("医学", "天文"): 0.95,
    ("医学", "网络安全"): 0.88,
    ("医学", "生态"): 0.72,
    ("医学", "材料科学"): 0.64,
    ("医学", "金融"): 0.82,
    ("医学", "游戏"): 0.9,
    ("医学", "社会传播"): 0.76,
}


class MechanismGenomeLibrary:
    """机制基因库：存机制，不存文档；驱动远距离随机碰撞。"""

    def __init__(self, seed_path: Path | None = None):
        root = Path(__file__).resolve().parents[3]
        self.seed_path = seed_path or root / "data" / "seed_mechanisms.json"
        self._genomes: list[MechanismGenome] = []
        self._by_domain: dict[str, list[MechanismGenome]] = defaultdict(list)
        self.load()

    def load(self) -> None:
        raw = json.loads(self.seed_path.read_text(encoding="utf-8"))
        self._genomes = [MechanismGenome(**item) for item in raw]
        self._by_domain.clear()
        for genome in self._genomes:
            self._by_domain[genome.domain].append(genome)

    def all_domains(self) -> list[DomainInfo]:
        return [
            DomainInfo(domain=domain, mechanisms=[m.name for m in mechanisms])
            for domain, mechanisms in sorted(self._by_domain.items())
        ]

    def get_by_domains(self, domains: list[str]) -> list[MechanismGenome]:
        results: list[MechanismGenome] = []
        for domain in domains:
            results.extend(self._by_domain.get(domain, []))
        return results

    def select_random_distant_domains(
        self,
        user_domain: str,
        essence: ProblemEssence,
        count: int | None = None,
    ) -> list[DomainInfo]:
        settings = get_settings()
        count = count or settings.domain_jump_count
        candidates: list[DomainInfo] = []

        for domain, mechanisms in self._by_domain.items():
            if domain == user_domain:
                continue
            distance = self._domain_distance(user_domain, domain)
            similarity = self._mechanism_similarity(essence, mechanisms)
            proximity_penalty = 1.0 - distance
            score = (
                settings.rdj_alpha * distance
                + settings.rdj_beta * similarity
                - settings.rdj_gamma * proximity_penalty
            )
            # IdeaForge 偏好“中等相似”，过高相似可能只是近邻重组。
            if similarity > 0.92:
                score *= 0.85
            if similarity < 0.2:
                score *= 0.75

            candidates.append(
                DomainInfo(
                    domain=domain,
                    mechanisms=[m.name for m in mechanisms],
                    distance_from_user=round(distance, 3),
                    mechanism_similarity=round(similarity, 3),
                    jump_score=round(score, 3),
                )
            )

        return self._temperature_sample(candidates, count, settings.rdj_temperature)

    def _domain_distance(self, source: str, target: str) -> float:
        if source == target:
            return 0.0
        direct = DOMAIN_DISTANCE_HINTS.get((source, target))
        if direct is not None:
            return direct
        reverse = DOMAIN_DISTANCE_HINTS.get((target, source))
        if reverse is not None:
            return reverse
        # 未知领域对默认视作远距离，给随机碰撞空间。
        return 0.78 + random.random() * 0.17

    def _mechanism_similarity(self, essence: ProblemEssence, mechanisms: list[MechanismGenome]) -> float:
        essence_terms = set()
        for field in [
            essence.objects,
            essence.goals,
            essence.constraints,
            essence.conflicts,
            essence.failure_modes,
            [essence.abstract_pattern],
        ]:
            for item in field:
                essence_terms.update(self._normalize_terms(item))

        best = 0.0
        for mechanism in mechanisms:
            tags = set(mechanism.mechanism_tags + mechanism.conflict_tags)
            text_terms = set()
            text_terms.update(tags)
            text_terms.update(self._normalize_terms(mechanism.problem_solved))
            for step in mechanism.mechanism_steps:
                text_terms.update(self._normalize_terms(step))

            symbolic = self._symbolic_similarity(essence, mechanism)
            lexical = len(essence_terms & text_terms) / max(1, len(essence_terms | text_terms))
            best = max(best, symbolic * 0.75 + lexical * 0.25)
        return min(1.0, best)

    def _symbolic_similarity(self, essence: ProblemEssence, mechanism: MechanismGenome) -> float:
        text = " ".join(
            essence.goals
            + essence.constraints
            + essence.conflicts
            + essence.failure_modes
            + [essence.abstract_pattern]
        )
        tags = set(mechanism.mechanism_tags + mechanism.conflict_tags)
        score = 0.2
        if any(k in text for k in ["噪声", "弱", "异常", "早期", "早筛"]):
            if tags & {"weak_signal", "noise_modeling", "anomaly_correlation", "rare_event", "transient"}:
                score += 0.45
        if any(k in text for k in ["稀疏", "罕见", "低频"]):
            if tags & {"rare_event", "weak_link", "fraud_ring", "partial_observation"}:
                score += 0.2
        if any(k in text for k in ["误报", "阈值", "特异"]):
            if tags & {"threshold", "background_subtraction", "zero_trust"}:
                score += 0.15
        if any(k in text for k in ["传播", "轨迹", "扩散"]):
            if tags & {"trajectory", "cascade", "risk_propagation", "propagation_blocking"}:
                score += 0.15
        return min(1.0, score * mechanism.transferability_score)

    @staticmethod
    def _normalize_terms(text: str) -> set[str]:
        return {
            token.strip(" ,，。:：;；()（）[]【】").lower()
            for token in text.replace("_", " ").split()
            if token.strip()
        }

    @staticmethod
    def _temperature_sample(items: list[DomainInfo], count: int, temperature: float) -> list[DomainInfo]:
        pool = sorted(items, key=lambda item: item.jump_score, reverse=True)
        selected: list[DomainInfo] = []
        while pool and len(selected) < count:
            scores = [max(0.001, item.jump_score) for item in pool]
            logits = [score / max(0.1, temperature) for score in scores]
            max_logit = max(logits)
            weights = [math.exp(logit - max_logit) for logit in logits]
            chosen = random.choices(pool, weights=weights, k=1)[0]
            selected.append(chosen)
            pool.remove(chosen)
        return selected


_library: MechanismGenomeLibrary | None = None


def get_mechanism_library() -> MechanismGenomeLibrary:
    global _library
    if _library is None:
        _library = MechanismGenomeLibrary()
    return _library
