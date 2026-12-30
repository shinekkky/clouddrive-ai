import { get, post, del } from './http'
import type { Classification, SimilarityGroup, Suggestion, TagOut } from '@/types/api'

export function classify(files: string[] = []) {
  return post<{ items: Classification[] }>('/api/organization/classify', { file_ids: files })
}

export function listClassifications() {
  return get<{ items: Classification[] }>('/api/organization/classifications')
}

export function setClassificationStatus(id: string, status: 'accepted' | 'rejected') {
  return post<Classification>(`/api/organization/classifications/${id}/status`, { status })
}

export function listTags() {
  return get<TagOut[]>('/api/organization/tags')
}

export function extractTags(fileId: string) {
  return post<TagOut[]>(`/api/organization/files/${fileId}/tags/extract`)
}

export function addTag(fileId: string, name: string, tagType = 'keyword') {
  return post<TagOut>(`/api/organization/files/${fileId}/tags?name=${encodeURIComponent(name)}&tag_type=${tagType}`)
}

export function removeTag(fileId: string, tagId: string) {
  return del<void>(`/api/organization/files/${fileId}/tags/${tagId}`)
}

export function listSimilarity(groupType?: string) {
  const qs = groupType ? `?group_type=${groupType}` : ''
  return get<SimilarityGroup[]>(`/api/organization/similarity${qs}`)
}

export function detectSimilarity() {
  return post<Record<string, number>>('/api/organization/similarity/detect')
}

export function listAiSuggestions() {
  return get<Suggestion[]>('/api/organization/ai-suggestions')
}

export function executeSuggestion(id: string) {
  return post<{ status: string; operation_id: string | null }>(`/api/organization/ai-suggestions/${id}/execute`)
}

export function rejectSuggestion(id: string) {
  return post<{ status: string }>(`/api/organization/ai-suggestions/${id}/reject`)
}

export function undoOperation(operationId: string) {
  return post<{ status: string }>(`/api/organization/undo?operation_id=${encodeURIComponent(operationId)}`)
}
