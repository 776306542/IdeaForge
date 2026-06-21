# IdeaForge（异域创意熔炉）— 系统架构设计

> **核心使命**：不是回答问题，而是制造高质量的新问题、新假设和新机制。

## 一、创新公式

```
Innovation = Problem Essence × Random Domain Jump × Mechanism Transfer
           × Mechanism Fusion × Mechanism Mutation × Evolution Selection

简称：PE-RDJ-MT-MF-MM-ES
```

## 二、系统架构总览

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Vue3 Frontend (IdeaForge UI)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │ Problem Input│  │ Forge Monitor│  │ Idea Gallery │  │ Evolution Tree   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────────┘ │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │ REST / SSE
┌───────────────────────────────────▼─────────────────────────────────────────┐
│                         FastAPI Gateway (API Layer)                         │
│  /forge/run  /forge/{id}/status  /ideas  /mechanisms  /domains  /health     │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────┐
│                    LangGraph Workflow Engine (7 Stages)                       │
│                                                                               │
│  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐      │
│  │Stage 1  │──▶│Stage 2  │──▶│Stage 3  │──▶│Stage 4  │──▶│Stage 5  │      │
│  │PE       │   │RDJ      │   │MT       │   │MF+MM    │   │Hypothesis│     │
│  │问题本质  │   │远距跳转  │   │机制提取  │   │机制炼金  │   │假设生成   │     │
│  └─────────┘   └─────────┘   └─────────┘   └─────────┘   └────┬────┘      │
│                                                                  │           │
│                    ┌─────────┐   ┌─────────┐                    │           │
│                    │Stage 7  │◀──│Stage 6  │◀───────────────────┘           │
│                    │ES       │   │Critic   │                                │
│                    │进化选择  │   │批判社会  │                                │
│                    └────┬────┘   └─────────┘                                │
│                         │ (loop until max_generations)                      │
└─────────────────────────┼───────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│ LLM Abstract  │ │ Mechanism     │ │ PostgreSQL    │
│ Layer         │ │ Genome Library│ │ (Runs/Ideas)  │
│ (非RAG)       │ │ (JSON+PG)     │ │               │
└───────────────┘ └───────┬───────┘ └───────────────┘
                          │
                  ┌───────▼───────┐
                  │ Neo4j         │
                  │ Mechanism     │
                  │ Graph         │
                  └───────────────┘
```

## 三、Agent 架构

```
                    ┌─────────────────────┐
                    │   Orchestrator      │
                    │   (LangGraph State) │
                    └──────────┬──────────┘
                               │
     ┌─────────────────────────┼─────────────────────────┐
     │                         │                         │
     ▼                         ▼                         ▼
┌─────────────┐        ┌─────────────┐        ┌─────────────┐
│ Essence     │        │ Domain      │        │ Mechanism   │
│ Extractor   │        │ Jumper      │        │ Alchemist   │
│ Agent       │        │ Agent       │        │ Agent       │
└─────────────┘        └─────────────┘        └─────────────┘
     │                         │                         │
     └─────────────────────────┼─────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │   Critic Society    │
                    │  ┌─────┐ ┌─────┐   │
                    │  │Sci  │ │Eng  │   │
                    │  ├─────┤ ├─────┤   │
                    │  │Skep │ │Comp │   │
                    │  ├─────┤ └─────┘   │
                    │  │Fut  │           │
                    │  └─────┘           │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │ Evolution Selector  │
                    │ (Top-K + Mutation)  │
                    └─────────────────────┘
```

### Critic Society 评分维度

| Agent | 维度 | 权重 |
|-------|------|------|
| Scientist | 科学合理性 | 0.25 |
| Engineer | 工程可实现性 | 0.20 |
| Skeptic | 漏洞与风险 | 0.20 |
| Competitor | 新颖性/差异化 | 0.20 |
| Futurist | 长期潜力 | 0.15 |

## 四、数据模型

### PostgreSQL

- `forge_runs` — 锻造任务
- `problem_essences` — 问题本质
- `domain_jumps` — 领域跳转记录
- `mechanism_genomes` — 机制基因
- `fused_mechanisms` — 融合/变异机制
- `innovation_hypotheses` — 创新假设
- `critic_evaluations` — 批判评价
- `evolution_generations` — 进化代次

### Neo4j 机制图谱

```cypher
(:Domain {name, embedding_vector})
(:Mechanism {id, name, tags, transferability})
(:ProblemPattern {essence_hash, objects, goals})
(:Idea {id, name, score})

(Domain)-[:HAS_MECHANISM]->(Mechanism)
(Mechanism)-[:FUSED_FROM]->(Mechanism)
(Mechanism)-[:CONFLICTS_WITH {type}]->(Mechanism)
(Mechanism)-[:TRANSFERRED_TO]->(ProblemPattern)
(ProblemPattern)-[:SPAWNED]->(Idea)
(Idea)-[:EVOLVED_FROM]->(Idea)
```

## 五、远距离领域跳转算法 (RDJ)

```python
score(domain, problem_essence) = α * domain_distance(user_domain, domain)
                               + β * mechanism_similarity(essence, domain.mechanisms)
                               - γ * semantic_proximity(user_domain, domain)  # 惩罚近邻

# 选择策略：高距离 + 中等机制相似度
# random.sample from top candidates with temperature
```

## 六、机制炼金算法 (MF + MM)

### Fusion 组合
- A+B, A+C, B+C, A+B+C
- Conflict-driven fusion (中心化 vs 分布式等)

### Mutation 操作
- `replace` — 替换子步骤
- `delete` — 删除步骤
- `amplify` — 强化某机制
- `invert` — 反转逻辑
- `recurse` — 递归嵌套
- `nest` — 层级嵌套

## 七、进化选择算法 (ES)

```
fitness(idea) = Σ(critic_score_i × weight_i) + diversity_bonus

每代：
1. 按 fitness 排序
2. 保留 Top-K (默认 3)
3. 对 Top-K 执行 mechanism mutation
4. 重新进入 Stage 4-6
5. 记录 generation lineage
```

## 八、LLM 使用原则

| 用途 | 允许 | 禁止 |
|------|------|------|
| 问题抽象 | ✅ | |
| 机制抽象 | ✅ | |
| 机制融合/变异 | ✅ | |
| 批判评估 | ✅ | |
| 知识检索 | | ❌ |
| 文档问答 | | ❌ |
| 论文总结 | | ❌ |

LLM 接口通过 `LLMProvider` 抽象，支持 OpenAI / Anthropic / 本地模型。

运行约束：
- 系统不提供 mock LLM fallback。
- 未配置真实 API Key，或模型 API 不可连接时，锻造流程不得启动。
- 前端提供“测试模型 API”入口，对应后端 `GET /forge/llm/test`。

## 九、MVP 范围

### 包含
- 完整 7 阶段 LangGraph 工作流
- 15 个预置领域 + 机制种子库
- Critic Society 五 Agent 并行评价
- 3 代进化循环
- FastAPI REST API + SSE 进度流
- Vue3 锻造监控界面
- PostgreSQL 持久化
- Neo4j 图谱（可选，MVP 可降级为内存图）

### 后续路线图

| 阶段 | 功能 |
|------|------|
| v0.2 | 领域 embedding 空间可视化 |
| v0.3 | 用户自定义领域/机制注入 |
| v0.4 | 多用户协作 + 假设投票 |
| v0.5 | 机制图谱 GNN 推荐跳转 |
| v1.0 | 产研对接 + 假设验证追踪 |

## 十、项目结构

```
idea/
├── docs/ARCHITECTURE.md
├── docker-compose.yml
├── backend/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── api/
│       ├── core/
│       ├── models/
│       ├── schemas/
│       ├── services/
│       ├── agents/
│       ├── workflows/
│       └── llm/
├── frontend/
│   └── (Vue3 + Vite)
└── data/
    └── seed_mechanisms.json
```
