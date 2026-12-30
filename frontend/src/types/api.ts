// API contracts — mirror backend Pydantic schemas (backend/schemas/*).

export type FeatureStatus = 'implemented' | 'interface_established' | 'not_implemented'

export type FileType =
  | 'document' | 'spreadsheet' | 'presentation' | 'image'
  | 'pdf' | 'video' | 'audio' | 'archive' | 'other'

export type FileStatus = 'active' | 'trashed' | 'deleted'
export type IndexStatus = 'pending' | 'parsing' | 'indexed' | 'failed' | 'skipped'
export type QueryType = 'keyword' | 'natural_language'
export type SearchStrategy = 'bm25' | 'vector' | 'hybrid' | 'rrf' | 'reranker' | 'personalized'
export type RecommendationType = 'recent' | 'similar' | 'related' | 'behavioral'

export interface FileOut {
  id: string
  name: string
  title: string | null
  mime_type: string
  file_type: FileType
  size_bytes: number
  version: number
  status: FileStatus
  index_status: IndexStatus
  is_favorite: boolean
  folder_id: string | null
  checksum: string | null
  created_at: string
  updated_at: string
  last_accessed_at: string | null
}

export interface FileListResponse {
  items: FileOut[]
  total: number
  page: number
  page_size: number
}

export interface StorageOverview {
  used_bytes: number
  quota_bytes: number
  file_count: number
  folder_count: number
  index_pending_count: number
  index_failed_count: number
}

export interface ActivityItem {
  id: string
  event_name: string
  page: string | null
  occurred_at: string
}

export interface HomeOverview {
  storage: StorageOverview
  recent_files: FileOut[]
  recent_uploads: FileOut[]
  recent_activity: ActivityItem[]
  ai_discovery: { status: FeatureStatus; note: string }
}

export interface SearchFilters {
  file_types?: FileType[]
  folder_id?: string | null
  tags?: string[]
  created_after?: string | null
  created_before?: string | null
}

export interface SearchRequest {
  query: string
  query_type?: QueryType
  strategy?: SearchStrategy
  filters?: SearchFilters | null
  page?: number
  page_size?: number
}

export interface SearchHit {
  file: FileOut
  score: number
  hit_type: 'name' | 'content' | 'tag'
  snippet: string | null
  source_label: string | null
  source_position: number | null
  rank: number | null
  relevance_explanation: string | null
  rerank_score: number | null
}

export interface SearchResponse {
  query: string
  normalized_query: string | null
  intent: Record<string, unknown> | null
  strategy: SearchStrategy
  status: FeatureStatus
  total: number
  hits: SearchHit[]
  latency_ms: number
  timings: Record<string, number>
  search_log_id: string | null
  note: string | null
}

export interface OrganizationSuggestion {
  id: string
  type: 'classify' | 'tag' | 'rename' | 'merge_folder' | 'delete_duplicate'
  title: string
  description: string
  confidence: number | null
  targets: string[]
  preview: Record<string, unknown> | null
}

export interface OrganizationSuggestionsResponse {
  status: FeatureStatus
  suggestions: OrganizationSuggestion[]
  note: string | null
}

export interface RecommendationItem {
  id: string
  file: FileOut
  recommendation_type: RecommendationType
  score: number
  reason: string | null
}

export interface RecommendationResponse {
  status: FeatureStatus
  items: RecommendationItem[]
  note: string | null
}

export interface AssistantQueryResponse {
  status: FeatureStatus
  conversation_id: string | null
  message: {
    id: string
    role: string
    content: string
    citations: unknown[]
    refused: boolean
    created_at: string
  } | null
  note: string | null
}

export interface ConversationSummary {
  id: string
  title: string | null
  message_count: number
  created_at: string
  updated_at: string
}

export interface FeatureStatusOut {
  feature: string
  status: FeatureStatus
  note: string | null
}

export interface OverviewResponse {
  period: string
  active_users: number
  total_files: number
  total_searches: number
  total_events: number
  search_success_rate: number | null
  zero_result_rate: number | null
  recommendation_ctr: number | null
  ai_feature_usage: Record<string, number>
}

export interface FunnelStage {
  stage: string
  count: number
  conversion_rate: number | null
}

export interface FunnelResponse {
  period: string
  stages: FunnelStage[]
}

export interface Classification {
  id: string
  file_id: string
  category: string
  subcategory: string | null
  labels: string[] | null
  confidence: number
  source: 'rule' | 'ai' | 'user'
  reason: string | null
  status: string
  created_at: string
}

export interface TagOut {
  id: string
  name: string
  tag_type: string
  is_ai_generated: boolean
  color: string | null
}

export interface SimilarityGroup {
  id: string
  group_type: 'duplicate' | 'similar' | 'version'
  file_ids: string[]
  score: number | null
  reason: string | null
  confidence: number
  status: string
}

export interface Suggestion {
  id: string
  file_id: string | null
  suggestion_type: string
  suggested_action: string
  reason: string | null
  confidence: number
  status: string
  created_at: string
}

export interface Citation {
  citation_number: number | null
  file_id: string
  file_name: string
  chunk_id: string | null
  chunk_index: number | null
  source: string | null
  source_position: number | null
  snippet: string
  score: number | null
}

export interface AssistantAnswer {
  status: 'answered' | 'refused' | 'unavailable' | 'not_found'
  conversation_id: string | null
  message_id: string | null
  content: string | null
  citations: Citation[]
  reason: string | null
}
