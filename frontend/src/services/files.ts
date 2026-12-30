import { get, patch, del, upload, download } from './http'
import type { FileListResponse, FileOut, FileType, HomeOverview, StorageOverview } from '@/types/api'

export function getHome(limit = 10) {
  return get<HomeOverview>(`/api/home?limit=${limit}`)
}

export function listFiles(params: {
  file_type?: FileType
  folder_id?: string | null
  is_favorite?: boolean
  query?: string
  page?: number
  page_size?: number
} = {}) {
  const qs = new URLSearchParams()
  if (params.file_type) qs.set('file_type', params.file_type)
  if (params.folder_id) qs.set('folder_id', params.folder_id)
  if (params.is_favorite !== undefined) qs.set('is_favorite', String(params.is_favorite))
  if (params.query) qs.set('query', params.query)
  qs.set('page', String(params.page ?? 1))
  qs.set('page_size', String(params.page_size ?? 50))
  return get<FileListResponse>(`/api/files?${qs.toString()}`)
}

export function recentFiles(scope: 'used' | 'uploaded' = 'used', pageSize = 20) {
  return get<FileListResponse>(`/api/files/recent?scope=${scope}&page_size=${pageSize}`)
}

export function getStorage() {
  return get<StorageOverview>('/api/users/me/storage')
}

export function updateFile(fileId: string, body: { name?: string; is_favorite?: boolean; folder_id?: string | null }) {
  return patch<FileOut>(`/api/files/${fileId}`, body)
}

export function deleteFile(fileId: string) {
  return del<void>(`/api/files/${fileId}`)
}

export function uploadFile(file: File) {
  return upload<{ file: FileOut; index_status: string }>('/api/files/upload', file)
}

export async function downloadFile(fileId: string, filename: string) {
  const blob = await download(`/api/files/${fileId}/download`)
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
