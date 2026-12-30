import { get, post } from './http'
import type { FunnelResponse, OverviewResponse } from '@/types/api'

export function getOverview() {
  return get<OverviewResponse>('/api/analytics/overview')
}

export function getSearchFunnel() {
  return get<FunnelResponse>('/api/analytics/search-funnel')
}

export function getRecommendationFunnel() {
  return get<FunnelResponse>('/api/analytics/recommendation')
}

export function getSearchTerms() {
  return get<{ items: { query: string; count: number }[] }>('/api/analytics/search-terms')
}

export function getZeroResult() {
  return get<{ items: { query: string; count: number }[] }>('/api/analytics/zero-result')
}

export function getStrategyComparison() {
  return get<{ items: Record<string, unknown>[] }>('/api/analytics/strategy-comparison')
}

export function getFileTypePerformance() {
  return get<{ items: { file_type: string; hits: number }[] }>('/api/analytics/file-types')
}

export function getQueryTypeAnalysis() {
  return get<{ items: { query_type: string; count: number }[] }>('/api/analytics/query-types')
}

export function getFeedbackAnalysis() {
  return get<{ items: { rating: number; count: number }[] }>('/api/analytics/feedback')
}

export function trackEvent(event_name: string, event_properties?: Record<string, unknown>, page?: string) {
  return post<unknown>('/api/events', { event_name, event_properties, page })
}

export interface EvaluationRun {
  id: string
  run_type: string
  dataset_version: string
  model: string | null
  metrics: Record<string, unknown>
  summary: string | null
  duration_ms: number
  executed_at: string
}

export function runAssistantEval() {
  return post<Record<string, unknown>>('/api/evaluation/assistant/run')
}

export function runClassificationEval() {
  return post<Record<string, unknown>>('/api/evaluation/classification/run')
}

export function listEvaluationRuns(runType?: string) {
  const qs = runType ? `?run_type=${runType}` : ''
  return get<EvaluationRun[]>(`/api/evaluation/runs${qs}`)
}

export function getProductMetrics() {
  return get<Record<string, number | null>>('/api/analytics/product-metrics')
}
