export interface DatasetFileRecord {
  file_name: string
  relative_path: string
  folder_group: string
  extension: string
  format: 'pdf' | 'xlsx' | 'pptx' | 'kmz' | 'other'
  category: string
  size_bytes: number
  size_mb: number
  modified_at_utc: string
  processing_status: string
  source?: 'dataset' | 'upload'
}

export interface InventoryResponse {
  datasets_dir: string
  exists: boolean
  scanned_at_utc: string
  total_files: number
  total_size_mb: number
  counts_by_format: Record<string, number>
  files: DatasetFileRecord[]
}

export interface DashboardSummary {
  total_findings: number
  findings_by_severity: Record<string, number>
  confirmed_findings: number
  unverified_findings: number
  pending_review: number
  accepted_findings: number
  rejected_findings: number
  investigating_findings: number
  skipped_validation_checks: number
  skipped_rule_ids: string[]
  total_manual_corrections: number
  total_audit_entries: number
}

export interface SourceDocumentRef {
  document_id: string
  file_name: string
  relative_path: string
  file_format: string
  reference: string
}

export interface ValidationFinding {
  finding_id: string
  rule_id: string
  rule_version: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  verification_status: 'confirmed' | 'unverified' | 'skipped'
  officer_decision: string
  source_documents: SourceDocumentRef[]
  explanation: string
}

export interface FindingDetailResponse {
  finding: ValidationFinding
  latest_reviewer: string | null
  latest_reason: string | null
  updated_at_utc: string | null
}

export interface FindingsListResponse {
  total_matching: number
  items: FindingDetailResponse[]
}

export interface RuleMetadata {
  rule_id: string
  rule_name: string
  description: string
  severity: string
  required_inputs: string[]
  applicable_scope: string
  evidence_requirements: string[]
  rule_version: string
  standard_reference?: string | null
  clause_number?: string | null
  standards_verification_status?: string
}

export interface RuleExecutionSummary {
  rule_id: string
  rule_name: string
  rule_version: string
  severity: string
  applicable_scope: string
  status: 'executed' | 'skipped'
  skip_reason: string | null
  findings_count: number
  confirmed_count: number
  unverified_count: number
  findings_with_evidence_count: number
}

export interface ValidationRunReport {
  run_id: string
  executed_at_utc: string
  total_rules: number
  executed_rules: number
  skipped_rules: number
  total_findings: number
  confirmed_findings: number
  unverified_findings: number
  evidence_coverage_pct: number
  rule_summaries: RuleExecutionSummary[]
}

export async function fetchLatestValidation(): Promise<ValidationRunReport | null> {
  return fetchJson('/api/v1/validation/latest')
}

export interface DemoStatusResponse {
  demo_mode: boolean
  cached_outputs_available: boolean
  validation_run_id: string | null
  cached_generated_at_utc: string | null
  restored_findings_count: number
  pending_review_count: number
  reviewed_count: number
  warnings: string[]
}

export interface ExtractionDocSummary {
  document_id: string
  file_name: string
  relative_path: string
  status: string
  records_extracted: number
  tables_extracted: number
  engineering_candidates_extracted: number
  formula_errors_detected: number
  warnings: string[]
  error_message: string | null
  extracted_at_utc: string
}

export interface DocumentPreviewSample {
  reference: string
  content_type: string
  status: string
  content: unknown
}

export interface DocumentPreviewResponse {
  document_id: string
  file_name: string
  status: string
  samples: DocumentPreviewSample[]
}

export interface ExportMetadata {
  export_type: string
  file_path: string
  file_size_bytes: number
  generated_at_utc: string
  validation_run_id: string | null
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new Error('Unable to reach the Vistaar backend service.')
  }
  if (!res.ok) {
    if (res.status >= 500) {
      throw new Error(
        'Vistaar backend service is currently unavailable. Please ensure the API server is running on port 8000.'
      )
    }
    throw new Error(`Request could not be completed (status ${res.status}).`)
  }
  return res.json() as Promise<T>
}

export interface OverviewDataBundle {
  inventory: InventoryResponse
  dashboard: DashboardSummary
  findings: FindingsListResponse
  rules: RuleMetadata[]
  demoStatus: DemoStatusResponse
  extractionStatus: ExtractionDocSummary[]
}

export async function loadOverviewData(): Promise<OverviewDataBundle> {
  const [inventory, dashboard, findings, rules, demoStatus, extractionStatus] =
    await Promise.all([
      fetchJson<InventoryResponse>('/api/v1/inventory'),
      fetchJson<DashboardSummary>('/api/v1/workbench/dashboard'),
      fetchJson<FindingsListResponse>('/api/v1/workbench/findings?limit=100'),
      fetchJson<RuleMetadata[]>('/api/v1/validation/rules'),
      fetchJson<DemoStatusResponse>('/api/v1/demo/status'),
      fetchJson<ExtractionDocSummary[]>('/api/v1/extraction/status'),
    ])

  return { inventory, dashboard, findings, rules, demoStatus, extractionStatus }
}

export async function triggerValidationRun(): Promise<{ run_id: string; total_findings: number }> {
  return fetchJson('/api/v1/validation/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  })
}

export async function triggerPdfReport(): Promise<ExportMetadata> {
  return fetchJson('/api/v1/reports/pdf', { method: 'POST' })
}

export async function fetchDocumentPreview(
  relativePath: string,
  documentId?: string
): Promise<DocumentPreviewResponse> {
  const qs = documentId
    ? `document_id=${encodeURIComponent(documentId)}&limit=5`
    : `relative_path=${encodeURIComponent(relativePath)}&limit=5`
  return fetchJson(`/api/v1/extraction/preview?${qs}`)
}

export async function reprocessDocument(relativePath: string): Promise<void> {
  await fetchJson('/api/v1/extraction/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ relative_paths: [relativePath], force: true }),
  })
}

export interface ExtractionSummaryStats {
  total_documents: number
  total_records: number
  total_tables: number
  chainage_records: number
  structures: number
  boq_items: number
  extraction_errors: number
  ambiguous_records: number
}

export interface ExtractedRecordItem {
  document_id: string
  file_name: string
  relative_path: string
  file_format: string
  reference: string
  content: unknown
  content_type: string
  extraction_method: string
  confidence: number | null
  extraction_status: string
  error_message?: string | null
}

export async function fetchExtractionSummary(): Promise<ExtractionSummaryStats> {
  return fetchJson('/api/v1/extraction/summary')
}

export async function fetchExtractionRecords(params: {
  document_id?: string
  content_type?: string
  limit?: number
}): Promise<{ count: number; items: ExtractedRecordItem[] }> {
  const sp = new URLSearchParams()
  if (params.document_id) sp.set('document_id', params.document_id)
  if (params.content_type) sp.set('content_type', params.content_type)
  sp.set('limit', String(params.limit ?? 50))
  return fetchJson(`/api/v1/extraction/records?${sp.toString()}`)
}

export async function runAllExtraction(force = false): Promise<{ processed_count: number; skipped_count: number; total_records_extracted: number }> {
  return fetchJson('/api/v1/extraction/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ force }),
  })
}

export function getDocumentFileUrl(relativePath: string): string {
  return `/api/v1/inventory/file?relative_path=${encodeURIComponent(relativePath)}`
}

export async function fetchUploadedDocuments(): Promise<DatasetFileRecord[]> {
  try {
    const res = await fetchJson<{ files: DatasetFileRecord[] }>('/api/v1/inventory/uploads')
    return res.files ?? []
  } catch {
    return []
  }
}

export function uploadDocumentFile(
  file: File,
  onProgress?: (pct: number) => void
): Promise<DatasetFileRecord> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `/api/v1/inventory/upload?filename=${encodeURIComponent(file.name)}`)
    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable && onProgress) {
        onProgress(Math.round((ev.loaded / ev.total) * 100))
      }
    }
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText) as DatasetFileRecord)
        } catch {
          reject(new Error('Invalid upload response from server.'))
        }
      } else {
        try {
          const err = JSON.parse(xhr.responseText) as { detail?: string }
          reject(new Error(err.detail || `Upload failed (status ${xhr.status}).`))
        } catch {
          reject(new Error(`Upload failed (status ${xhr.status}).`))
        }
      }
    }
    xhr.onerror = () => reject(new Error('Network error during file upload.'))
    xhr.send(file)
  })
}

export interface EvidenceRecord {
  source_documents: SourceDocumentRef[]
  supporting_context: Record<string, unknown>[]
  extracted_values?: Record<string, unknown>
  expected_values?: Record<string, unknown>
}

export interface AuditEntryRecord {
  audit_id?: string
  finding_id: string
  action: string
  actor: string
  timestamp_utc: string
  previous_decision?: string | null
  new_decision?: string | null
  reason?: string | null
  details?: string | null
}

export async function fetchWorkbenchFindings(limit = 100): Promise<FindingsListResponse> {
  return fetchJson(`/api/v1/workbench/findings?limit=${limit}`)
}

export async function fetchValidationRules(): Promise<RuleMetadata[]> {
  return fetchJson('/api/v1/validation/rules')
}

export async function fetchFindingEvidence(findingId: string): Promise<EvidenceRecord> {
  return fetchJson(`/api/v1/workbench/findings/${encodeURIComponent(findingId)}/evidence`)
}

export async function fetchFindingAudit(findingId: string): Promise<AuditEntryRecord[]> {
  return fetchJson(`/api/v1/workbench/findings/${encodeURIComponent(findingId)}/audit`)
}

export async function submitFindingReview(
  findingId: string,
  payload: { decision: 'accepted' | 'rejected' | 'investigating'; reason: string; reviewer: string }
): Promise<FindingDetailResponse> {
  return fetchJson(`/api/v1/workbench/findings/${encodeURIComponent(findingId)}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function submitManualCorrection(
  findingId: string,
  payload: {
    field_name: string
    original_value: string
    corrected_value: string
    reason: string
    reviewer: string
    revalidate: boolean
  }
): Promise<unknown> {
  return fetchJson(`/api/v1/workbench/findings/${encodeURIComponent(findingId)}/correct`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export interface SystemHealthResponse {
  status: string
  app_name: string
  version: string
  environment: string
  datasets_dir: string
  datasets_accessible: boolean
  timestamp_utc: string
}

export async function fetchSystemHealth(): Promise<SystemHealthResponse> {
  return fetchJson('/health')
}
