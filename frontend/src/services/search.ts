import { get, post } from './http'
import type { SearchRequest, SearchResponse, SearchStrategy } from '@/types/api'

export function search(body: SearchRequest) {
  return post<SearchResponse>('/api/search', body)
}

export function searchHistory() {
  return get<{ items: unknown[] }>('/api/search/history')
}

export function searchFeedback(body: { search_log_id?: string; file_id?: string; rating: number; comment?: string }) {
  return post<{ status: string }>('/api/search/feedback', body)
}

// Only strategies with a real backend implementation are exposed here.
export const STRATEGIES: { value: SearchStrategy; label: string; hint: string }[] = [
  { value: 'bm25', label: '关键词 (BM25)', hint: '文件名 + 内容精确匹配' },
  { value: 'vector', label: '向量检索', hint: 'BGE 语义相似度' },
  { value: 'hybrid', label: '混合检索', hint: 'BM25 + 向量加权融合' },
  { value: 'rrf', label: '混合 + RRF', hint: '倒数排名融合' },
  { value: 'reranker', label: 'RRF + 重排', hint: '交叉编码器精排' },
]

export const FILE_TYPE_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: '全部类型' },
  { value: 'document', label: '文档' },
  { value: 'spreadsheet', label: '表格' },
  { value: 'presentation', label: '演示文稿' },
  { value: 'pdf', label: 'PDF' },
  { value: 'image', label: '图片' },
  { value: 'video', label: '视频' },
  { value: 'audio', label: '音频' },
]
