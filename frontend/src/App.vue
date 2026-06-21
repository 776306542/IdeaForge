<script setup lang="ts">
import { computed, ref } from "vue";

type DomainInfo = {
  domain: string;
  mechanisms: string[];
  distance_from_user: number;
  mechanism_similarity: number;
  jump_score: number;
};

type CriticEvaluation = {
  agent_role: string;
  score: number;
  feedback: string;
  suggestions: string[];
};

type IdeaWithCritics = {
  hypothesis: {
    id: string;
    idea_name: string;
    core_mechanism: string;
    source_domains: string[];
    innovation_path: string;
    expected_value: string;
    potential_risk: string;
    fitness_score: number;
    generation: number;
  };
  evaluations: CriticEvaluation[];
  composite_score: number;
};

type ForgeRunDetail = {
  run_id: string;
  status: string;
  input_domain: string;
  input_problem: string;
  problem_essence?: {
    objects: string[];
    goals: string[];
    constraints: string[];
    conflicts: string[];
    failure_modes: string[];
    abstract_pattern: string;
  };
  jumped_domains: DomainInfo[];
  extracted_mechanisms: Array<{ id: string; name: string; domain: string; mechanism_steps: string[] }>;
  fused_mechanisms: Array<{ id: string; name: string; fusion_type: string; mechanism_steps: string[]; description: string }>;
  generations: Array<{ generation: number; ideas: IdeaWithCritics[]; survivors: string[] }>;
  final_ideas: IdeaWithCritics[];
  current_stage: string;
  error?: string;
};

const domain = ref("医学");
const problem = ref("癌症早筛");
const maxGenerations = ref(3);
const topK = ref(3);
const loading = ref(false);
const testingApi = ref(false);
const error = ref("");
const apiStatus = ref("");
const result = ref<ForgeRunDetail | null>(null);
const language = ref<"zh" | "en">("zh");

const apiBase = import.meta.env.VITE_API_BASE || "http://localhost:8000";

const bestIdea = computed(() => result.value?.final_ideas?.[0]);

const copy = {
  zh: {
    eyebrow: "IdeaForge / 异域创意熔炉",
    title: "不是回答问题，而是制造新机制、新假设和新问题。",
    subtitle: "PE-RDJ-MT-MF-MM-ES：问题本质抽取 × 远距离随机跳转 × 机制迁移 × 机制融合 × 机制变异 × 进化选择。",
    input: "锻造输入",
    domain: "目标领域",
    problem: "待锻造问题",
    generations: "代数",
    forge: "启动跨域机制碰撞",
    forging: "机制锻造中...",
    testApi: "测试模型 API",
    testingApi: "测试中...",
    apiOk: "模型 API 连接成功",
    apiRequired: "必须配置并连通真实模型 API；无 API 时系统不会运行。",
    waiting: "等待锻造",
    waitingDesc: "输入一个问题，系统会先忽略领域表层语义，抽取底层问题本质，再随机跳转到远距离机制域。",
    stage1: "Stage 1 / Problem Essence",
    stage2: "Stage 2 / 远距离领域随机跳转",
    stage4: "Stage 4 / 机制炼金",
    distance: "距离",
    mechSimilarity: "机制相似",
    topHypothesis: "Top Hypothesis",
    innovationPath: "创新路径：",
    expectedValue: "预期价值：",
    risk: "潜在风险：",
    evolution: "Generation Evolution",
    failed: "锻造失败",
    apiFailed: "模型 API 测试失败",
    switchLang: "English",
  },
  en: {
    eyebrow: "IdeaForge / Exotic Idea Furnace",
    title: "It does not answer questions. It forges new mechanisms, hypotheses, and problems.",
    subtitle: "PE-RDJ-MT-MF-MM-ES: Problem Essence × Random Domain Jump × Mechanism Transfer × Fusion × Mutation × Evolution Selection.",
    input: "Forge Input",
    domain: "Target Domain",
    problem: "Problem To Forge",
    generations: "Generations",
    forge: "Start Cross-Domain Collision",
    forging: "Forging mechanisms...",
    testApi: "Test Model API",
    testingApi: "Testing...",
    apiOk: "Model API connected",
    apiRequired: "A real model API is required. IdeaForge will not run without a working API.",
    waiting: "Ready To Forge",
    waitingDesc: "Enter a problem. The system extracts its essence first, then jumps to distant mechanism domains.",
    stage1: "Stage 1 / Problem Essence",
    stage2: "Stage 2 / Random Distant Domain Jump",
    stage4: "Stage 4 / Mechanism Alchemy",
    distance: "Distance",
    mechSimilarity: "mechanism similarity",
    topHypothesis: "Top Hypothesis",
    innovationPath: "Innovation path: ",
    expectedValue: "Expected value: ",
    risk: "Potential risk: ",
    evolution: "Generation Evolution",
    failed: "Forge failed",
    apiFailed: "Model API test failed",
    switchLang: "中文",
  },
};

const text = computed(() => copy[language.value]);

async function forge() {
  loading.value = true;
  error.value = "";
  result.value = null;
  try {
    const response = await fetch(`${apiBase}/forge/run-sync`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        domain: domain.value,
        problem: problem.value,
        max_generations: maxGenerations.value,
        top_k: topK.value,
        language: language.value,
      }),
    });
    if (!response.ok) {
      throw new Error(await response.text());
    }
    result.value = await response.json();
  } catch (err) {
    error.value = err instanceof Error ? err.message : text.value.failed;
  } finally {
    loading.value = false;
  }
}

async function testApi() {
  testingApi.value = true;
  error.value = "";
  apiStatus.value = "";
  try {
    const response = await fetch(`${apiBase}/forge/llm/test`);
    if (!response.ok) {
      throw new Error(await response.text());
    }
    const payload = await response.json();
    apiStatus.value = `${text.value.apiOk}: ${payload.provider} / ${payload.model}`;
  } catch (err) {
    error.value = `${text.value.apiFailed}: ${err instanceof Error ? err.message : ""}`;
  } finally {
    testingApi.value = false;
  }
}

function toggleLanguage() {
  language.value = language.value === "zh" ? "en" : "zh";
}
</script>

<template>
  <main class="shell">
    <section class="hero">
      <div>
        <p class="eyebrow">{{ text.eyebrow }}</p>
        <h1>{{ text.title }}</h1>
        <p class="subtitle">
          {{ text.subtitle }}
        </p>
      </div>
      <button class="language-toggle" @click="toggleLanguage">{{ text.switchLang }}</button>
    </section>

    <section class="grid">
      <aside class="panel control">
        <h2>{{ text.input }}</h2>
        <label>
          {{ text.domain }}
          <input v-model="domain" />
        </label>
        <label>
          {{ text.problem }}
          <textarea v-model="problem" rows="4" />
        </label>
        <div class="row">
          <label>
            {{ text.generations }}
            <input v-model.number="maxGenerations" type="number" min="1" max="5" />
          </label>
          <label>
            Top K
            <input v-model.number="topK" type="number" min="1" max="5" />
          </label>
        </div>
        <button class="secondary" :disabled="testingApi" @click="testApi">
          {{ testingApi ? text.testingApi : text.testApi }}
        </button>
        <button :disabled="loading" @click="forge">
          {{ loading ? text.forging : text.forge }}
        </button>
        <p class="note">{{ text.apiRequired }}</p>
        <p v-if="apiStatus" class="success">{{ apiStatus }}</p>
        <p v-if="error" class="error">{{ error }}</p>
      </aside>

      <section class="panel output">
        <template v-if="!result">
          <div class="empty">
            <h2>{{ text.waiting }}</h2>
            <p>{{ text.waitingDesc }}</p>
          </div>
        </template>

        <template v-else>
          <div class="status">
            <span>{{ result.status }}</span>
            <strong>{{ result.current_stage }}</strong>
          </div>

          <section class="block">
            <h2>{{ text.stage1 }}</h2>
            <p class="essence">{{ result.problem_essence?.abstract_pattern }}</p>
            <div class="chips">
              <span v-for="item in result.problem_essence?.conflicts" :key="item">{{ item }}</span>
            </div>
          </section>

          <section class="block">
            <h2>{{ text.stage2 }}</h2>
            <div class="cards three">
              <article v-for="item in result.jumped_domains" :key="item.domain" class="card">
                <h3>{{ item.domain }}</h3>
                <p>{{ text.distance }} {{ item.distance_from_user }} / {{ text.mechSimilarity }} {{ item.mechanism_similarity }}</p>
                <small>jump score {{ item.jump_score }}</small>
              </article>
            </div>
          </section>

          <section class="block">
            <h2>{{ text.stage4 }}</h2>
            <div class="cards">
              <article v-for="item in result.fused_mechanisms" :key="item.id" class="card">
                <h3>{{ item.name }}</h3>
                <p>{{ item.description }}</p>
                <ol>
                  <li v-for="step in item.mechanism_steps" :key="step">{{ step }}</li>
                </ol>
              </article>
            </div>
          </section>

          <section class="block highlight" v-if="bestIdea">
            <h2>{{ text.topHypothesis }}</h2>
            <h3>{{ bestIdea.hypothesis.idea_name }}</h3>
            <p>{{ bestIdea.hypothesis.core_mechanism }}</p>
            <p><strong>{{ text.innovationPath }}</strong>{{ bestIdea.hypothesis.innovation_path }}</p>
            <p><strong>{{ text.expectedValue }}</strong>{{ bestIdea.hypothesis.expected_value }}</p>
            <p><strong>{{ text.risk }}</strong>{{ bestIdea.hypothesis.potential_risk }}</p>
            <span class="score">Fitness {{ bestIdea.composite_score }}</span>
          </section>

          <section class="block">
            <h2>{{ text.evolution }}</h2>
            <div class="generation" v-for="gen in result.generations" :key="gen.generation">
              <h3>Generation {{ gen.generation }}</h3>
              <article v-for="idea in gen.ideas" :key="idea.hypothesis.id" class="idea">
                <div>
                  <strong>{{ idea.hypothesis.idea_name }}</strong>
                  <p>{{ idea.hypothesis.core_mechanism }}</p>
                </div>
                <span>{{ idea.composite_score }}</span>
              </article>
            </div>
          </section>
        </template>
      </section>
    </section>
  </main>
</template>
