<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  getFeedbackAnalysis,
  getFileTypePerformance,
  getOverview,
  getProductMetrics,
  getQueryTypeAnalysis,
  getRecommendationFunnel,
  getSearchFunnel,
  getSearchTerms,
  getStrategyComparison,
  getZeroResult,
  listEvaluationRuns,
  runAssistantEval,
  runClassificationEval,
  type EvaluationRun,
} from '@/services/analytics'
import type { FunnelResponse, OverviewResponse } from '@/types/api'
import StateViews from '@/components/StateViews.vue'
import FunnelView from '@/components/FunnelView.vue'

const loading = ref(true)
const error = ref<string | null>(null)
const overview = ref<OverviewResponse | null>(null)
const searchFunnel = ref<FunnelResponse | null>(null)
const recFunnel = ref<FunnelResponse | null>(null)
const terms = ref<{ query: string; count: number }[]>([])
const zeroResult = ref<{ query: string; count: number }[]>([])
const strategy = ref<Record<string, unknown>[]>([])
const fileTypes = ref<{ file_type: string; hits: number }[]>([])
const queryTypes = ref<{ query_type: string; count: number }[]>([])
const feedback = ref<{ rating: number; count: number }[]>([])
const evalRuns = ref<EvaluationRun[]>([])
const evalRunning = ref('')
const evalMsg = ref<string | null>(null)
const productMetrics = ref<Record<string, number | null>>({})

async function load() {
  loading.value = true
  error.value = null
  try {
    const [o, sf, rf, t, z, st, ft, qt, fb] = await Promise.all([
      getOverview(),
      getSearchFunnel(),
      getRecommendationFunnel(),
      getSearchTerms(),
      getZeroResult(),
      getStrategyComparison(),
      getFileTypePerformance(),
      getQueryTypeAnalysis(),
      getFeedbackAnalysis(),
    ])
    overview.value = o
    searchFunnel.value = sf
    recFunnel.value = rf
    terms.value = t.items
    zeroResult.value = z.items
    strategy.value = st.items
    fileTypes.value = ft.items
    queryTypes.value = qt.items
    feedback.value = fb.items
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加载失败'
  } finally {
    loading.value = false
  }
  loadEvalRuns()
  getProductMetrics().then((m) => (productMetrics.value = m)).catch(() => {})
}

async function loadEvalRuns() {
  try {
    evalRuns.value = await listEvaluationRuns()
  } catch {
    evalRuns.value = []
  }
}

async function runEval(type: 'assistant' | 'classification') {
  evalRunning.value = type
  evalMsg.value = null
  try {
    if (type === 'assistant') await runAssistantEval()
    else await runClassificationEval()
    evalMsg.value = '评估完成，已保存历史记录'
    await loadEvalRuns()
  } catch (e) {
    evalMsg.value = e instanceof Error ? e.message : '评估失败'
  } finally {
    evalRunning.value = ''
  }
}

function pctV(v: unknown): string {
  return typeof v === 'number' ? `${(v * 100).toFixed(1)}%` : '—'
}

function pct(v: number | null | undefined): string {
  return v === null || v === undefined ? '—' : `${(v * 100).toFixed(1)}%`
}

onMounted(load)
</script>

<template>
  <div class="page admin-page">
    <StateViews :loading="loading" :error="error" :on-retry="load">
      <template v-if="overview">
        <div class="stat-grid">
          <div class="stat card"><div class="stat-value">{{ overview.total_files }}</div><div class="stat-label">文件总数</div></div>
          <div class="stat card"><div class="stat-value">{{ overview.total_searches }}</div><div class="stat-label">搜索次数</div></div>
          <div class="stat card"><div class="stat-value">{{ pct(overview.zero_result_rate) }}</div><div class="stat-label">零结果率</div></div>
          <div class="stat card"><div class="stat-value">{{ pct(overview.recommendation_ctr) }}</div><div class="stat-label">推荐 CTR</div></div>
        </div>

        <section class="mt-4">
          <h3>搜索漏斗</h3>
          <FunnelView :funnel="searchFunnel" />
        </section>

        <section class="mt-4">
          <h3>推荐漏斗</h3>
          <FunnelView :funnel="recFunnel" />
        </section>

        <section class="mt-4 card">
          <h3>热门搜索词</h3>
          <table class="table">
            <thead><tr><th>查询</th><th>次数</th></tr></thead>
            <tbody>
              <tr v-for="t in terms" :key="t.query"><td>{{ t.query }}</td><td>{{ t.count }}</td></tr>
              <tr v-if="!terms.length"><td colspan="2" class="muted small">暂无数据</td></tr>
            </tbody>
          </table>
        </section>

        <section class="mt-4 card">
          <h3>零结果查询</h3>
          <table class="table">
            <thead><tr><th>查询</th><th>次数</th></tr></thead>
            <tbody>
              <tr v-for="t in zeroResult" :key="t.query"><td>{{ t.query }}</td><td>{{ t.count }}</td></tr>
              <tr v-if="!zeroResult.length"><td colspan="2" class="muted small">暂无零结果</td></tr>
            </tbody>
          </table>
        </section>

        <section class="mt-4 card">
          <h3>搜索策略效果对比（在线用户行为）</h3>
          <table class="table">
            <thead><tr><th>策略</th><th>总数</th><th>成功率</th><th>零结果率</th><th>平均耗时</th><th>P95耗时</th></tr></thead>
            <tbody>
              <tr v-for="s in strategy" :key="String(s.strategy)">
                <td>{{ s.strategy }}</td>
                <td>{{ s.total }}</td>
                <td>{{ pct(s.success_rate as number | null) }}</td>
                <td>{{ pct(s.zero_result_rate as number | null) }}</td>
                <td>{{ s.avg_latency_ms ?? '—' }}ms</td>
                <td>{{ s.p95_latency_ms ?? '—' }}ms</td>
              </tr>
              <tr v-if="!strategy.length"><td colspan="6" class="muted small">暂无数据</td></tr>
            </tbody>
          </table>
          <p class="muted small">⚠️ 以上为在线用户行为数据；离线 Benchmark 结果见 <code>benchmark/reports/latest.md</code>，两者不可混同。</p>
        </section>

        <section class="mt-4 card">
          <h3>不同文件类型的搜索命中</h3>
          <table class="table">
            <thead><tr><th>文件类型</th><th>命中次数</th></tr></thead>
            <tbody>
              <tr v-for="f in fileTypes" :key="f.file_type"><td>{{ f.file_type }}</td><td>{{ f.hits }}</td></tr>
              <tr v-if="!fileTypes.length"><td colspan="2" class="muted small">暂无数据</td></tr>
            </tbody>
          </table>
        </section>

        <section class="mt-4 card">
          <h3>Query 类型分析</h3>
          <table class="table">
            <thead><tr><th>类型</th><th>次数</th></tr></thead>
            <tbody>
              <tr v-for="q in queryTypes" :key="q.query_type"><td>{{ q.query_type }}</td><td>{{ q.count }}</td></tr>
              <tr v-if="!queryTypes.length"><td colspan="2" class="muted small">暂无数据</td></tr>
            </tbody>
          </table>
        </section>

        <section class="mt-4 card">
          <h3>搜索反馈分析</h3>
          <table class="table">
            <thead><tr><th>评分</th><th>次数</th></tr></thead>
            <tbody>
              <tr v-for="f in feedback" :key="f.rating"><td>{{ f.rating }}</td><td>{{ f.count }}</td></tr>
              <tr v-if="!feedback.length"><td colspan="2" class="muted small">暂无反馈</td></tr>
            </tbody>
          </table>
        </section>

        <section class="mt-4 card">
          <h3>核心产品指标</h3>
          <table class="table">
            <thead><tr><th>指标</th><th>值</th></tr></thead>
            <tbody>
              <tr><td>搜索后文件打开率</td><td>{{ pctV(productMetrics.search_open_rate) }}</td></tr>
              <tr><td>搜索结果点击率</td><td>{{ pctV(productMetrics.search_ctr) }}</td></tr>
              <tr><td>搜索零结果率</td><td>{{ pctV(productMetrics.search_zero_result_rate) }}</td></tr>
              <tr><td>分类建议采纳率</td><td>{{ pctV(productMetrics.classification_acceptance_rate) }}</td></tr>
              <tr><td>整理建议采纳率</td><td>{{ pctV(productMetrics.organization_suggestion_acceptance_rate) }}</td></tr>
              <tr><td>整理撤销率</td><td>{{ pctV(productMetrics.organization_undo_rate) }}</td></tr>
              <tr><td>助手有效回答率</td><td>{{ pctV(productMetrics.assistant_answer_rate) }}</td></tr>
              <tr><td>助手拒答率</td><td>{{ pctV(productMetrics.assistant_refusal_rate) }}</td></tr>
              <tr><td>引用点击率</td><td>{{ pctV(productMetrics.citation_click_rate) }}</td></tr>
            </tbody>
          </table>
          <p class="muted small">指标口径见 <code>docs/analytics-metrics.md</code>；样本不足时显示「—」。</p>
        </section>

        <section class="mt-4 card">
          <h3>AI Evaluation</h3>
          <div class="eval-actions">
            <button class="btn btn-secondary" :disabled="!!evalRunning" @click="runEval('assistant')">
              {{ evalRunning === 'assistant' ? '运行中…' : '运行助手评估' }}
            </button>
            <button class="btn btn-secondary" :disabled="!!evalRunning" @click="runEval('classification')">
              {{ evalRunning === 'classification' ? '运行中…' : '运行分类评估' }}
            </button>
          </div>
          <p v-if="evalMsg" class="muted small mt-2">{{ evalMsg }}</p>
          <div v-if="evalRuns.length" class="mt-4">
            <h3>历史评估记录</h3>
            <table class="table">
              <thead><tr><th>类型</th><th>数据集</th><th>模型</th><th>指标</th><th>耗时</th></tr></thead>
              <tbody>
                <tr v-for="r in evalRuns" :key="r.id">
                  <td>{{ r.run_type }}</td>
                  <td>{{ r.dataset_version }}</td>
                  <td class="small">{{ r.model || '—' }}</td>
                  <td class="small">{{ r.summary }}</td>
                  <td>{{ (r.duration_ms / 1000).toFixed(1) }}s</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </StateViews>
  </div>
</template>

<style scoped>
.admin-page {
  max-width: 960px;
}
.stat-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-3);
}
@media (min-width: 640px) {
  .stat-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}
.stat-value {
  font-size: var(--font-size-2xl);
  font-weight: 700;
  color: var(--color-primary);
}
.stat-label {
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
}
h3 {
  font-size: var(--font-size-md);
  margin: 0 0 var(--space-2);
}
.table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--font-size-sm);
}
.table th,
.table td {
  text-align: left;
  padding: var(--space-2);
  border-bottom: 1px solid var(--color-border);
}
.table th {
  color: var(--color-text-secondary);
  font-weight: 550;
}
.eval-actions {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}
</style>
