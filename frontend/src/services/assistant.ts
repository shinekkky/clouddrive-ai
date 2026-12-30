import { get, post, del } from './http'
import type { AssistantAnswer, Citation, ConversationSummary } from '@/types/api'

export function assistantQuery(query: string, conversationId?: string, fileIds?: string[]) {
  return post<AssistantAnswer>('/api/assistant/query', {
    query,
    conversation_id: conversationId ?? null,
    file_ids: fileIds ?? null,
  })
}

export function listConversations() {
  return get<{ items: ConversationSummary[] }>('/api/assistant/conversations')
}

export function createConversation() {
  return post<{ id: string; title: string }>('/api/assistant/conversations')
}

export function getMessages(conversationId: string) {
  return get<{ items: { id: string; role: string; content: string; citations: unknown[]; refused: boolean; created_at: string }[] }>(
    `/api/assistant/conversations/${conversationId}/messages`,
  )
}

export function deleteConversation(conversationId: string) {
  return del<void>(`/api/assistant/conversations/${conversationId}`)
}

export function summarizeFile(fileId: string) {
  return post<{ status: string; summary: string | null; key_points?: unknown[]; reason?: string }>('/api/assistant/summary', { file_id: fileId })
}

export function compareFiles(fileIds: string[]) {
  return post<{ status: string; content?: string; reason?: string }>('/api/assistant/compare', { file_ids: fileIds })
}

export function citationClick(citationId: string) {
  return post<{ status: string }>(`/api/assistant/citations/${citationId}/click`)
}

export function llmStatus() {
  return get<{ available: boolean; provider: string | null; model: string }>('/api/assistant/llm-status')
}
