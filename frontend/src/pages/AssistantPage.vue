<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  assistantQuery,
  citationClick,
  compareFiles,
  createConversation,
  getMessages,
  listConversations,
  llmStatus,
} from '@/services/assistant'
import { listFiles } from '@/services/files'
import type { Citation, ConversationSummary, FileOut } from '@/types/api'
import { useToastStore } from '@/stores/toast'

const toast = useToastStore()

interface Msg {
  id?: string
  role: 'user' | 'assistant'
  content: string
  citations?: Citation[]
  refused?: boolean
}

const input = ref('')
const sending = ref(false)
const conversations = ref<ConversationSummary[]>([])
const currentId = ref<string | null>(null)
const messages = ref<Msg[]>([])
const llm = ref<{ available: boolean; model: string } | null>(null)

const quickPrompts = ['总结我的文件', '查找某个项目资料', '提取文档中的时间节点', '搜索策略有哪些？']

async function loadConversations() {
  try {
    conversations.value = (await listConversations()).items
  } catch {
    /* non-fatal */
  }
}

async function newConversation() {
  const c = await createConversation()
  currentId.value = c.id
  messages.value = []
  await loadConversations()
}

async function openConversation(id: string) {
  currentId.value = id
  try {
    const res = await getMessages(id)
    messages.value = res.items.map((m) => ({
      id: m.id,
      role: m.role as 'user' | 'assistant',
      content: m.content,
      citations: m.citations as unknown as Citation[],
      refused: m.refused,
    }))
  } catch {
    messages.value = []
  }
}

async function send(text?: string) {
  const q = (text ?? input.value).trim()
  if (!q || sending.value) return
  if (!currentId.value) await newConversation()
  input.value = ''
  messages.value.push({ role: 'user', content: q })
  sending.value = true
  try {
    const r = await assistantQuery(q, currentId.value ?? undefined)
    messages.value.push({
      id: r.message_id ?? undefined,
      role: 'assistant',
      content: r.content ?? '(无内容)',
      citations: r.citations,
      refused: r.status === 'refused',
    })
  } catch (e) {
    toast.error(e instanceof Error ? e.message : '请求失败')
  } finally {
    sending.value = false
    await loadConversations()
  }
}

async function onCitation(c: Citation) {
  toast.info(`已定位：${c.file_name}${c.source_position ? `（来源 ${c.source_position}）` : ''}`)
}

const compareOpen = ref(false)
const compareFilesList = ref<FileOut[]>([])
const compareSelected = ref<Set<string>>(new Set())
const compareResult = ref<string | null>(null)
const compareLoading = ref(false)
const compareError = ref<string | null>(null)

async function openCompare() {
  compareOpen.value = true
  compareResult.value = null
  compareError.value = null
  compareSelected.value = new Set()
  try {
    compareFilesList.value = (await listFiles({ page_size: 100 })).items
  } catch {
    compareFilesList.value = []
  }
}

function toggleCompare(id: string) {
  const next = new Set(compareSelected.value)
  if (next.has(id)) next.delete(id)
  else if (next.size < 5) next.add(id)
  else toast.info('最多选择 5 个文件')
  compareSelected.value = next
}

async function runCompare() {
  if (compareSelected.value.size < 2) {
    toast.info('请选择 2–5 个文件')
    return
  }
  compareLoading.value = true
  compareError.value = null
  try {
    const r = await compareFiles([...compareSelected.value])
    if (r.status === 'generated' && r.content) compareResult.value = r.content
    else compareError.value = r.reason || '对比失败'
  } catch (e) {
    compareError.value = e instanceof Error ? e.message : '对比失败'
  } finally {
    compareLoading.value = false
  }
}

onMounted(async () => {
  await loadConversations()
  llm.value = await llmStatus().catch(() => null)
  if (conversations.value.length) await openConversation(conversations.value[0].id)
})
</script>

<template>
  <div class="page assistant">
    <div class="head card">
      <div class="head-row">
        <button class="btn btn-secondary" @click="newConversation">＋ 新对话</button>
        <span v-if="llm" class="muted small">
          {{ llm.available ? `模型 ${llm.model}` : 'LLM 未配置' }}
        </span>
      </div>
    </div>

    <div v-if="conversations.length > 1" class="conv-strip">
      <button
        v-for="c in conversations"
        :key="c.id"
        class="chip"
        :class="{ active: c.id === currentId }"
        @click="openConversation(c.id)"
      >
        {{ c.title || '会话' }}
      </button>
    </div>

    <div class="messages">
      <div v-if="!messages.length" class="empty muted small">开始提问，或使用快捷提问。</div>
      <div v-for="(m, i) in messages" :key="i" class="msg" :class="m.role">
        <div class="bubble">
          <div v-if="m.refused" class="refused-badge">⚠️ 无证据拒答</div>
          <div class="msg-text">{{ m.content }}</div>
          <div v-if="m.citations?.length" class="citations">
            <div v-for="(c, idx) in m.citations" :key="idx" class="citation" @click="onCitation(c)">
              <span class="cite-num">[{{ c.citation_number }}]</span>
              <span class="cite-name">{{ c.file_name }}</span>
              <span class="muted small">{{ c.snippet?.slice(0, 60) }}…</span>
            </div>
          </div>
        </div>
      </div>
      <div v-if="sending" class="msg assistant"><div class="bubble muted small">思考中…</div></div>
    </div>

    <div class="quick">
      <button v-for="p in quickPrompts" :key="p" class="chip" @click="send(p)">{{ p }}</button>
      <button class="chip compare-trigger" @click="openCompare">⇄ 对比文件</button>
    </div>

    <div class="composer">
      <input v-model="input" class="input" placeholder="问我关于你文件的问题…" @keyup.enter="send()" />
      <button class="btn btn-primary" :disabled="sending || !input.trim()" @click="send()">发送</button>
    </div>

    <!-- Multi-file comparison modal -->
    <div v-if="compareOpen" class="overlay" @click.self="compareOpen = false">
      <div class="compare-sheet">
        <div class="sheet-head">
          <span class="sheet-title">对比文件（已选 {{ compareSelected.size }}/5）</span>
          <button class="sheet-close" @click="compareOpen = false">✕</button>
        </div>
        <template v-if="!compareResult">
          <div class="compare-list">
            <label v-for="f in compareFilesList" :key="f.id" class="compare-item" :class="{ on: compareSelected.has(f.id) }">
              <input type="checkbox" :checked="compareSelected.has(f.id)" @change="toggleCompare(f.id)" />
              <span class="compare-name">{{ f.name }}</span>
            </label>
          </div>
          <p v-if="compareError" class="compare-error">{{ compareError }}</p>
          <button class="btn btn-primary btn-block" :disabled="compareLoading || compareSelected.size < 2" @click="runCompare">
            {{ compareLoading ? '对比中…' : '开始对比' }}
          </button>
        </template>
        <template v-else>
          <div class="compare-result">{{ compareResult }}</div>
          <button class="btn btn-secondary btn-block" @click="compareResult = null">重新选择</button>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.assistant {
  display: flex;
  flex-direction: column;
  min-height: calc(100dvh - var(--header-height) - var(--bottom-nav-height));
}
.head-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.conv-strip {
  display: flex;
  gap: var(--space-2);
  overflow-x: auto;
  padding: var(--space-2) 0;
}
.chip {
  flex-shrink: 0;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  border-radius: var(--radius-pill);
  padding: var(--space-1) var(--space-3);
  font-size: var(--font-size-sm);
  cursor: pointer;
  color: var(--color-text-secondary);
}
.chip.active {
  background: var(--color-primary-weak);
  border-color: var(--color-primary);
  color: var(--color-primary);
}
.messages {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-3) 0;
  overflow-y: auto;
}
.empty {
  text-align: center;
  padding: var(--space-6) 0;
}
.msg {
  display: flex;
}
.msg.user {
  justify-content: flex-end;
}
.msg.assistant {
  justify-content: flex-start;
}
.bubble {
  max-width: 85%;
  padding: var(--space-3);
  border-radius: var(--radius-md);
}
.msg.user .bubble {
  background: var(--color-primary);
  color: #fff;
}
.msg.assistant .bubble {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
}
.refused-badge {
  font-size: var(--font-size-xs);
  color: var(--color-warning);
  margin-bottom: var(--space-1);
}
.msg-text {
  white-space: pre-wrap;
  line-height: 1.6;
}
.citations {
  margin-top: var(--space-2);
  border-top: 1px solid var(--color-border);
  padding-top: var(--space-2);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.citation {
  display: flex;
  gap: var(--space-2);
  align-items: baseline;
  font-size: var(--font-size-sm);
  cursor: pointer;
  padding: var(--space-1) 0;
}
.cite-num {
  color: var(--color-primary);
  font-weight: 600;
  flex-shrink: 0;
}
.cite-name {
  font-weight: 550;
  flex-shrink: 0;
}
.quick {
  display: flex;
  gap: var(--space-2);
  overflow-x: auto;
  padding: var(--space-2) 0;
}
.composer {
  display: flex;
  gap: var(--space-2);
  padding-top: var(--space-2);
}
.composer .input {
  flex: 1;
}
.compare-trigger {
  color: var(--color-primary);
  border-color: var(--color-primary);
}
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  z-index: 60;
  display: flex;
  align-items: flex-end;
}
.compare-sheet {
  width: 100%;
  max-height: 80dvh;
  background: var(--color-surface);
  border-radius: var(--radius-lg) var(--radius-lg) 0 0;
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.sheet-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.sheet-title {
  font-weight: 650;
}
.sheet-close {
  border: none;
  background: none;
  font-size: 18px;
  cursor: pointer;
}
.compare-list {
  max-height: 50dvh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.compare-item {
  display: flex;
  gap: var(--space-2);
  align-items: center;
  padding: var(--space-2);
  border-radius: var(--radius-sm);
  cursor: pointer;
}
.compare-item.on {
  background: var(--color-primary-weak);
}
.compare-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--font-size-sm);
}
.compare-error {
  color: var(--color-danger);
  font-size: var(--font-size-sm);
}
.compare-result {
  white-space: pre-wrap;
  line-height: 1.7;
  font-size: var(--font-size-sm);
  max-height: 50dvh;
  overflow-y: auto;
}
</style>
