import { get, post } from './http'
import type { RecommendationResponse } from '@/types/api'

export function getRecommendations(limit = 20) {
  return get<RecommendationResponse>(`/api/recommendations?limit=${limit}`)
}

export function recommendationFeedback(recommendationId: string, feedback: 'clicked' | 'hidden' | 'relevant' | 'not_relevant') {
  return post<{ status: string }>('/api/recommendations/feedback', {
    recommendation_id: recommendationId,
    feedback,
  })
}
