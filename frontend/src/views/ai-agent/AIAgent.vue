<template>
  <section class="agent-page">
    <aside class="agent-sidebar">
      <div class="brand-block">
        <span class="eyebrow">tModBase AI</span>
        <h1>tModBot</h1>
        <p>Ask questions against the live tModBase database, REST backend, and MySQL evidence tools.</p>
      </div>

      <button class="new-chat" type="button" @click="newConversation">
        <Plus class="icon" />
        New chat
      </button>

      <div class="session-list">
        <button
          v-for="session in sessions"
          :key="session.id"
          class="session-item"
          :class="{ active: session.id === activeId }"
          type="button"
          @click="selectSession(session.id)"
        >
          <MessageSquare class="icon" />
          <span>{{ session.title }}</span>
        </button>
      </div>
    </aside>

    <main class="agent-main">
      <header class="agent-header">
        <div>
          <span class="eyebrow">Database grounded assistant</span>
          <h2>Ask about datasets, modifications, enzymes, tRNAs, publications, and table structure.</h2>
        </div>
        <div class="agent-controls">
          <label>
            Model
            <select v-model="selectedModel" :disabled="loading || !modelOptions.length">
              <option v-for="model in modelOptions" :key="model" :value="model">{{ model }}</option>
            </select>
          </label>
          <label class="deep-toggle">
            <input v-model="deepReview" type="checkbox" :disabled="loading" />
            Deep retrieval
          </label>
        </div>
      </header>

      <div ref="messagePane" class="message-pane">
        <article
          v-for="message in activeMessages"
          :key="message.id"
          class="message-row"
          :class="message.role"
        >
          <div class="avatar">{{ message.role === 'user' ? 'U' : 'T' }}</div>
          <div class="bubble">
            <div
              v-if="message.role === 'assistant'"
              class="message-text markdown-body"
              v-html="renderMarkdown(message.content)"
            ></div>
            <div v-else class="message-text">{{ message.content }}</div>
            <details v-if="message.evidence" class="evidence">
              <summary>Evidence and tool trace</summary>
              <pre>{{ message.evidence }}</pre>
            </details>
          </div>
        </article>

        <article v-if="loading" class="message-row assistant">
          <div class="avatar">T</div>
          <div class="bubble loading-bubble">
            <div class="status-line">{{ progressStatus || 'Working' }}</div>
            <p>{{ progressDetail || 'Retrieving tModBase evidence.' }}</p>
            <ul v-if="toolTrace.length" class="tool-list">
              <li v-for="item in toolTrace" :key="item.id">
                <strong>{{ item.tool }}</strong>
                <span>{{ item.summary }}</span>
              </li>
            </ul>
            <ul v-if="judgeTrace.length" class="tool-list judge-list">
              <li v-for="item in judgeTrace" :key="item.id">
                <strong>{{ item.verdict }}</strong>
                <span>{{ item.summary }}</span>
              </li>
            </ul>
            <div v-if="draftPreview" class="draft-preview">
              <strong>{{ draftPreview.label }}</strong>
              <span>{{ draftPreview.content }}</span>
            </div>
          </div>
        </article>
      </div>

      <form class="composer" @submit.prevent="sendMessage">
        <textarea
          v-model="draft"
          :disabled="loading"
          placeholder="Example: Which tRNA modification datasets mention HEK293? What enzymes are related to m1A? Show the dataset_entry table structure."
          @keydown.enter.exact.prevent="sendMessage"
        ></textarea>
        <div class="composer-actions">
          <button class="ghost" type="button" :disabled="loading" @click="stopMessage">
            <Square class="icon" />
            Stop
          </button>
          <button class="primary" type="submit" :disabled="loading || !draft.trim()">
            <Send class="icon" />
            Send
          </button>
        </div>
      </form>
    </main>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { MessageSquare, Plus, Send, Square } from 'lucide-vue-next'

type Role = 'user' | 'assistant'

type ChatMessage = {
  id: number
  role: Role
  content: string
  evidence?: string
}

type ChatSession = {
  id: string
  chatId: string
  title: string
  messages: ChatMessage[]
  updatedAt: number
}

const storageKey = 'tmodbase_ai_agent_sessions'
const apiBase = import.meta.env.VITE_CHAT_API_BASE || '/chat/api'

const sessions = ref<ChatSession[]>([])
const activeId = ref('')
const draft = ref('')
const loading = ref(false)
const progressStatus = ref('')
const progressDetail = ref('')
const toolTrace = ref<{ id: number; tool: string; summary: string }[]>([])
const judgeTrace = ref<{ id: number; verdict: string; summary: string }[]>([])
const draftPreview = ref<{ label: string; content: string } | null>(null)
const selectedModel = ref('')
const modelOptions = ref<string[]>([])
const deepReview = ref(true)
const controller = ref<AbortController | null>(null)
const messagePane = ref<HTMLElement | null>(null)

const activeSession = computed(() => sessions.value.find(item => item.id === activeId.value) || null)
const activeMessages = computed(() => activeSession.value?.messages || [])

onMounted(async () => {
  loadSessions()
  await loadModels()
  if (!sessions.value.length) {
    await newConversation()
  } else {
    activeId.value = sessions.value[0].id
  }
})

async function loadModels() {
  try {
    const response = await fetch(`${apiBase}/models`, { cache: 'no-store' })
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const data = await response.json()
    modelOptions.value = data.available_models || data.model_options || []
    selectedModel.value = modelOptions.value.includes(data.active_model)
      ? data.active_model
      : modelOptions.value[0] || ''
  } catch {
    modelOptions.value = []
    selectedModel.value = ''
  }
}

function loadSessions() {
  try {
    const raw = localStorage.getItem(storageKey)
    sessions.value = raw ? JSON.parse(raw) : []
  } catch {
    sessions.value = []
  }
}

function persistSessions() {
  localStorage.setItem(storageKey, JSON.stringify(sessions.value))
}

async function newConversation() {
  const chatId = await openBackendSession()
  const id = `session_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`
  sessions.value.unshift({
    id,
    chatId,
    title: 'New tModBase chat',
    messages: [
      {
        id: Date.now(),
        role: 'assistant',
        content: 'Hello, I am tModBot. I can query live tModBase tables and return database-backed evidence.'
      }
    ],
    updatedAt: Date.now()
  })
  activeId.value = id
  persistSessions()
}

async function openBackendSession() {
  const response = await fetch(`${apiBase}/open?ts=${Date.now()}`, { cache: 'no-store' })
  if (!response.ok) throw new Error(`Unable to open chat session: ${response.status}`)
  const data = await response.json()
  return data.data || ''
}

function selectSession(id: string) {
  activeId.value = id
  void scrollToBottom()
}

async function sendMessage() {
  const session = activeSession.value
  const text = draft.value.trim()
  if (!session || !text || loading.value) return
  session.messages.push({ id: Date.now(), role: 'user', content: text })
  if (!session.title || session.title === 'New tModBase chat') {
    session.title = text.slice(0, 36) + (text.length > 36 ? '...' : '')
  }
  draft.value = ''
  loading.value = true
  progressStatus.value = 'Preparing request'
  progressDetail.value = ''
  toolTrace.value = []
  judgeTrace.value = []
  draftPreview.value = null
  const assistant: ChatMessage = { id: Date.now() + 1, role: 'assistant', content: '' }
  session.messages.push(assistant)
  await scrollToBottom()

  const aborter = new AbortController()
  controller.value = aborter
  try {
    const response = await fetch(`${apiBase}/chat_message/${encodeURIComponent(session.chatId)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', accept: 'text/event-stream' },
      body: JSON.stringify({
        message: text,
        stream: true,
        model: selectedModel.value,
        deep_review: deepReview.value,
        history: session.messages
          .filter(item => item.content && item.id !== assistant.id)
          .slice(-16)
          .map(item => ({ role: item.role, content: item.content }))
      }),
      signal: aborter.signal
    })
    if (!response.ok || !response.body) throw new Error(`HTTP ${response.status}`)
    await readEventStream(response, assistant)
  } catch (error: any) {
    if (error?.name !== 'AbortError') {
      assistant.content = `Sorry, the assistant request failed: ${error?.message || error}`
    }
  } finally {
    loading.value = false
    controller.value = null
    session.updatedAt = Date.now()
    persistSessions()
    await scrollToBottom()
  }
}

async function readEventStream(response: Response, assistant: ChatMessage) {
  const reader = response.body!.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const events = buffer.split('\n\n')
    buffer = events.pop() || ''
    for (const event of events) {
      const line = event.split('\n').find(item => item.startsWith('data:'))
      if (!line) continue
      const payload = line.replace(/^data:\s*/, '')
      if (payload === '[DONE]') return
      handleSsePayload(payload, assistant)
    }
    await scrollToBottom()
  }
}

function handleSsePayload(raw: string, assistant: ChatMessage) {
  try {
    const data = JSON.parse(raw)
    if (data.type === 'status') {
      progressStatus.value = data.status || ''
      progressDetail.value = data.detail || ''
    } else if (data.type === 'tool') {
      toolTrace.value.push({ id: Date.now() + toolTrace.value.length, tool: data.tool, summary: data.summary })
    } else if (data.type === 'judge') {
      judgeTrace.value.push({
        id: Date.now() + judgeTrace.value.length,
        verdict: data.verdict || 'judge',
        summary: data.summary || ''
      })
    } else if (data.type === 'draft_preview') {
      draftPreview.value = {
        label: data.label || 'Draft answer preview',
        content: data.content || ''
      }
    } else if (data.type === 'content') {
      assistant.content += data.content || ''
    } else if (data.type === 'content_replace') {
      assistant.content = data.content || ''
    } else if (data.type === 'evidence') {
      assistant.evidence = data.content || ''
    } else if (data.type === 'error') {
      assistant.content += `\n${data.content || 'Unknown error'}`
    }
  } catch {
    assistant.content += raw
  }
}

function stopMessage() {
  controller.value?.abort()
}

function escapeHtml(value: string) {
  return String(value || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function renderInlineMarkdown(value: string) {
  let html = escapeHtml(value)
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>')
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  html = html.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, (_match, label, href) => {
    return `<a href="${href}" target="_blank" rel="noopener noreferrer">${label}</a>`
  })
  return html
}

function renderMarkdown(value: string) {
  const text = String(value || '').replace(/\r\n/g, '\n').trim()
  if (!text) return ''

  const lines = text.split('\n')
  const blocks: string[] = []
  let paragraph: string[] = []
  let listItems: string[] = []
  let inCode = false
  let codeLines: string[] = []

  const flushParagraph = () => {
    if (!paragraph.length) return
    blocks.push(`<p>${paragraph.map(renderInlineMarkdown).join('<br>')}</p>`)
    paragraph = []
  }
  const flushList = () => {
    if (!listItems.length) return
    blocks.push(`<ol>${listItems.map(item => `<li>${renderInlineMarkdown(item)}</li>`).join('')}</ol>`)
    listItems = []
  }
  const flushCode = () => {
    blocks.push(`<pre><code>${escapeHtml(codeLines.join('\n'))}</code></pre>`)
    codeLines = []
  }

  for (const line of lines) {
    if (/^```/.test(line.trim())) {
      if (inCode) {
        flushCode()
        inCode = false
      } else {
        flushParagraph()
        flushList()
        inCode = true
      }
      continue
    }
    if (inCode) {
      codeLines.push(line)
      continue
    }
    if (!line.trim()) {
      flushParagraph()
      flushList()
      continue
    }
    const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/)
    if (ordered) {
      flushParagraph()
      listItems.push(ordered[1])
      continue
    }
    const unordered = line.match(/^\s*[-*]\s+(.+)$/)
    if (unordered) {
      flushParagraph()
      listItems.push(unordered[1])
      continue
    }
    flushList()
    paragraph.push(line.trim())
  }

  if (inCode) flushCode()
  flushParagraph()
  flushList()
  return blocks.join('')
}

async function scrollToBottom() {
  await nextTick()
  if (messagePane.value) {
    messagePane.value.scrollTop = messagePane.value.scrollHeight
  }
}
</script>

<style scoped>
.agent-page {
  display: grid;
  grid-template-columns: minmax(240px, 300px) minmax(0, 1fr);
  min-height: calc(100vh - 4rem);
  border: 1px solid hsl(var(--border));
  background: hsl(var(--background));
}

.agent-sidebar {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  border-right: 1px solid hsl(var(--border));
  padding: 1.25rem;
  background: hsl(var(--muted) / 0.35);
}

.brand-block h1,
.agent-header h2 {
  margin: 0.25rem 0;
  color: hsl(var(--foreground));
}

.brand-block p {
  margin: 0.5rem 0 0;
  color: hsl(var(--muted-foreground));
  line-height: 1.5;
}

.eyebrow {
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
  color: hsl(var(--primary));
}

.new-chat,
.session-item,
.primary,
.ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.4rem;
  border: 1px solid hsl(var(--border));
  border-radius: 6px;
  padding: 0.55rem 0.8rem;
  font-weight: 700;
}

.new-chat,
.primary {
  background: hsl(var(--primary));
  color: hsl(var(--primary-foreground));
}

.ghost,
.session-item {
  background: hsl(var(--background));
  color: hsl(var(--foreground));
}

.session-list {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  overflow: auto;
}

.session-item {
  justify-content: flex-start;
  width: 100%;
  text-align: left;
}

.session-item.active {
  border-color: hsl(var(--primary));
  background: hsl(var(--primary) / 0.1);
  color: hsl(var(--primary));
}

.icon {
  width: 1rem;
  height: 1rem;
  flex: 0 0 auto;
}

.agent-main {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  min-width: 0;
}

.agent-header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  border-bottom: 1px solid hsl(var(--border));
  padding: 1rem 1.25rem;
}

.agent-header h2 {
  max-width: 48rem;
  font-size: 1.05rem;
  line-height: 1.45;
}

.agent-controls {
  display: flex;
  align-items: end;
  gap: 0.75rem;
}

.agent-controls label {
  display: grid;
  gap: 0.35rem;
  color: hsl(var(--muted-foreground));
  font-size: 0.8rem;
}

.agent-controls select {
  min-width: 12rem;
  height: 2.25rem;
  border: 1px solid hsl(var(--border));
  border-radius: 6px;
  background: hsl(var(--background));
  padding: 0 0.6rem;
  color: hsl(var(--foreground));
}

.deep-toggle {
  display: flex !important;
  grid-template-columns: auto 1fr;
  align-items: center;
  height: 2.25rem;
  white-space: nowrap;
}

.message-pane {
  overflow: auto;
  padding: 1.25rem;
}

.message-row {
  display: grid;
  grid-template-columns: 2.25rem minmax(0, 1fr);
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.message-row.user {
  grid-template-columns: minmax(0, 1fr) 2.25rem;
}

.message-row.user .avatar {
  grid-column: 2;
  grid-row: 1;
}

.message-row.user .bubble {
  grid-column: 1;
  justify-self: end;
  background: hsl(var(--primary));
  color: hsl(var(--primary-foreground));
}

.avatar {
  display: grid;
  place-items: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: 50%;
  background: hsl(var(--muted));
  color: hsl(var(--foreground));
  font-weight: 800;
}

.bubble {
  max-width: 64rem;
  border: 1px solid hsl(var(--border));
  border-radius: 8px;
  padding: 0.85rem 1rem;
  background: hsl(var(--card));
  color: hsl(var(--card-foreground));
}

.message-text {
  white-space: pre-wrap;
  line-height: 1.65;
}

.markdown-body {
  white-space: normal;
}

.markdown-body :deep(p) {
  margin: 0 0 0.85rem;
}

.markdown-body :deep(p:last-child),
.markdown-body :deep(ol:last-child),
.markdown-body :deep(ul:last-child),
.markdown-body :deep(pre:last-child) {
  margin-bottom: 0;
}

.markdown-body :deep(ol),
.markdown-body :deep(ul) {
  display: grid;
  gap: 0.65rem;
  margin: 0 0 0.9rem 1.25rem;
  padding: 0;
}

.markdown-body :deep(li) {
  padding-left: 0.25rem;
}

.markdown-body :deep(strong) {
  font-weight: 800;
}

.markdown-body :deep(code) {
  border-radius: 4px;
  background: hsl(var(--muted));
  padding: 0.08rem 0.28rem;
  font-size: 0.92em;
}

.markdown-body :deep(pre) {
  overflow: auto;
  margin: 0 0 0.9rem;
  border-radius: 6px;
  background: hsl(var(--muted));
  padding: 0.75rem;
}

.markdown-body :deep(pre code) {
  display: block;
  background: transparent;
  padding: 0;
  white-space: pre;
}

.markdown-body :deep(a) {
  color: hsl(var(--primary));
  text-decoration: underline;
  text-underline-offset: 0.16rem;
}

.evidence {
  margin-top: 0.8rem;
  border-top: 1px solid hsl(var(--border));
  padding-top: 0.65rem;
}

.evidence summary {
  cursor: pointer;
  color: hsl(var(--primary));
  font-weight: 700;
}

.evidence pre {
  overflow: auto;
  margin: 0.6rem 0 0;
  white-space: pre-wrap;
  font-size: 0.82rem;
  line-height: 1.5;
}

.loading-bubble p {
  margin: 0.4rem 0;
  color: hsl(var(--muted-foreground));
}

.status-line {
  font-weight: 800;
}

.tool-list {
  display: grid;
  gap: 0.4rem;
  margin: 0.75rem 0 0;
  padding: 0;
  list-style: none;
}

.tool-list li {
  display: grid;
  gap: 0.15rem;
  border-left: 3px solid hsl(var(--primary));
  padding-left: 0.65rem;
}

.tool-list span {
  color: hsl(var(--muted-foreground));
}

.judge-list li {
  border-left-color: hsl(var(--accent-foreground));
}

.draft-preview {
  display: grid;
  gap: 0.25rem;
  margin-top: 0.75rem;
  border-left: 3px solid hsl(var(--primary));
  padding-left: 0.65rem;
}

.draft-preview span {
  color: hsl(var(--muted-foreground));
}

.composer {
  display: grid;
  gap: 0.75rem;
  border-top: 1px solid hsl(var(--border));
  padding: 1rem 1.25rem;
  background: hsl(var(--background));
}

.composer textarea {
  min-height: 5.25rem;
  resize: vertical;
  border: 1px solid hsl(var(--border));
  border-radius: 8px;
  padding: 0.8rem 0.9rem;
  background: hsl(var(--background));
  color: hsl(var(--foreground));
  line-height: 1.5;
}

.composer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.65rem;
}

button:disabled,
textarea:disabled,
select:disabled {
  cursor: not-allowed;
  opacity: 0.58;
}

@media (max-width: 860px) {
  .agent-page {
    grid-template-columns: 1fr;
  }

  .agent-sidebar {
    border-right: 0;
    border-bottom: 1px solid hsl(var(--border));
  }

  .session-list {
    max-height: 8rem;
  }

  .agent-header {
    display: grid;
  }

  .agent-controls {
    flex-wrap: wrap;
  }
}
</style>
