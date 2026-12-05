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

let _activeProjectId: string | null = null
let _projectGeneration = 0
let _projectAbortController: AbortController | null = null

export function getActiveProjectId(): string | null {
  return _activeProjectId
}

export function getProjectGeneration(): number {
  return _projectGeneration
}

export function setActiveProjectId(projectId: string | null): void {
  if (_activeProjectId !== projectId) {
    _projectGeneration += 1
    _projectAbortController?.abort()
    _projectAbortController = new AbortController()
  }
  _activeProjectId = projectId
}

export function withActiveProject(url: string): string {
  if (!_activeProjectId) return url
  if (
    !url.startsWith('/api/v1/') ||
    url.startsWith('/api/v1/projects') ||
    url.startsWith('/api/v1/health') ||
    url.startsWith('/api/v1/demo')
  ) {
    return url
  }
  if (url.includes('project_id=')) return url
  const sep = url.includes('?') ? '&' : '?'
  return `${url}${sep}project_id=${encodeURIComponent(_activeProjectId)}`
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const scopedUrl = withActiveProject(url)
  const isScoped = scopedUrl !== url || (_activeProjectId !== null && url.includes('project_id='))
  const reqGen = _projectGeneration
  const signal = init?.signal ?? (isScoped ? _projectAbortController?.signal : undefined)
  let res: Response
  try {
    res = await fetch(scopedUrl, { ...init, signal })
  } catch (err) {
    if ((err instanceof DOMException && err.name === 'AbortError') || (isScoped && reqGen !== _projectGeneration)) {
      throw new DOMException('Request superseded by project switch', 'AbortError')
    }
    throw new Error('Unable to reach the Vistaar backend service.')
  }
  if (isScoped && reqGen !== _projectGeneration) {
    throw new DOMException('Request superseded by project switch', 'AbortError')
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

export async function triggerExcelReport(): Promise<ExportMetadata> {
  return fetchJson('/api/v1/reports/excel', { method: 'POST' })
}

export async function triggerAuditReport(): Promise<ExportMetadata> {
  return fetchJson('/api/v1/reports/audit', { method: 'POST' })
}

export async function downloadReportFile(filename: string): Promise<void> {
  const url = withActiveProject(`/api/v1/reports/download/${encodeURIComponent(filename)}`)
  const res = await fetch(url)
  if (!res.ok) {
    throw new Error(`Download failed (status ${res.status}).`)
  }
  const blob = await res.blob()
  const objectUrl = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = objectUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(objectUrl)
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

export interface FormulaErrorGroupSummary {
  group_id: string
  group_type: string
  group_size: number
  root_candidate_count: number
  dependency_member_count: number
  workbooks: string[]
  worksheets: string[]
  error_types: string[]
  confidence_label: string
  evidence_summary: string
  limitations: string
  has_cycles: boolean
  review_status?: string
}

export interface RootCandidate {
  workbook: string
  worksheet: string
  cell: string
  formula: string
  cached_value: string
  original_classification: string
  candidate_reason: string
}

export interface DependencyMember {
  workbook: string
  worksheet: string
  cell: string
  formula: string
  cached_value: string
  original_classification: string
  upstream_error_cells: string[]
  dependency_type: string
}

export interface DependencyEdge {
  source_cell: string
  target_cell: string
  dependency_type: string
  relationship_description: string
  runtime_propagation_verified: false
}

export interface FormulaErrorGroupDetail {
  summary: FormulaErrorGroupSummary
  root_candidates: RootCandidate[]
  dependency_members: DependencyMember[]
  dependency_edges: DependencyEdge[]
  evidence_explanation: string
  known_limitations: string
}

export interface FormulaErrorGroupsListResponse {
  total_matching: number
  limit: number
  offset: number
  items: FormulaErrorGroupSummary[]
}

export interface FormulaErrorMemberCell {
  workbook: string
  worksheet: string
  cell: string
  formula: string
  cached_value: string
  original_classification: string
  role: string
}

export interface FormulaErrorMembersResponse {
  group_id: string
  total_members: number
  limit: number
  offset: number
  items: FormulaErrorMemberCell[]
}

export interface FormulaErrorSummary {
  total_input_records: number
  unique_records_grouped: number
  duplicates_removed: number
  total_groups: number
  total_root_candidates: number
  total_dependency_members: number
  total_standalone_errors: number
  total_unresolved_records: number
  total_cyclic_groups: number
  largest_group_size: number
  distribution_by_workbook: Record<string, number>
  distribution_by_error_type: Record<string, number>
}

export interface FormulaErrorGroupFilters {
  workbook?: string
  worksheet?: string
  group_type?: string
  error_type?: string
  confidence_label?: string
  cell_search?: string
  review_status?: string
  review_decision?: string
  limit?: number
  offset?: number
}

export async function getFormulaErrorSummary(): Promise<FormulaErrorSummary> {
  return fetchJson('/api/v1/formula-errors/summary')
}

export async function getFormulaErrorGroups(
  filters: FormulaErrorGroupFilters = {}
): Promise<FormulaErrorGroupsListResponse> {
  const params = new URLSearchParams()
  if (filters.workbook) params.set('workbook', filters.workbook)
  if (filters.worksheet) params.set('worksheet', filters.worksheet)
  if (filters.group_type) params.set('group_type', filters.group_type)
  if (filters.error_type) params.set('error_type', filters.error_type)
  if (filters.confidence_label) params.set('confidence_label', filters.confidence_label)
  if (filters.cell_search) params.set('cell_search', filters.cell_search)
  if (filters.review_status) params.set('review_status', filters.review_status)
  if (filters.review_decision) params.set('review_decision', filters.review_decision)
  if (filters.limit !== undefined) params.set('limit', String(filters.limit))
  if (filters.offset !== undefined) params.set('offset', String(filters.offset))
  const qs = params.toString()
  return fetchJson(`/api/v1/formula-errors/groups${qs ? `?${qs}` : ''}`)
}

export async function getFormulaErrorGroup(
  groupId: string
): Promise<FormulaErrorGroupDetail> {
  return fetchJson(`/api/v1/formula-errors/groups/${encodeURIComponent(groupId)}`)
}

export async function getFormulaErrorGroupMembers(
  groupId: string,
  pagination: { limit?: number; offset?: number } = {}
): Promise<FormulaErrorMembersResponse> {
  const params = new URLSearchParams()
  if (pagination.limit !== undefined) params.set('limit', String(pagination.limit))
  if (pagination.offset !== undefined) params.set('offset', String(pagination.offset))
  const qs = params.toString()
  return fetchJson(
    `/api/v1/formula-errors/groups/${encodeURIComponent(groupId)}/members${qs ? `?${qs}` : ''}`
  )
}

export type FormulaReviewDecision =
  | 'confirmed_issue'
  | 'not_an_issue'
  | 'needs_clarification'
  | 'deferred'

export interface EvidenceSnapshotCell {
  workbook?: string
  worksheet?: string
  cell?: string
  formula?: string
  cached_value?: string
  original_classification?: string
}

export interface EvidenceSnapshot {
  group_id?: string
  group_type?: string
  member_count?: number
  workbooks?: string[]
  worksheets?: string[]
  error_types?: string[]
  root_candidates?: EvidenceSnapshotCell[]
  dependency_members?: EvidenceSnapshotCell[]
  dependency_edges?: Array<Record<string, unknown>>
  is_partial?: boolean
}

export interface FormulaGroupReviewRecord {
  review_id: string
  group_id: string
  decision: FormulaReviewDecision
  notes: string
  reviewer: string | null
  previous_decision: FormulaReviewDecision | null
  created_at_utc: string
  updated_at_utc: string
  evidence_snapshot?: EvidenceSnapshot | null
  evidence_changed?: boolean | null
  evidence_diff_fields?: string[]
}

export interface FormulaGroupReviewHistoryEntry {
  history_id: string
  review_id: string
  group_id: string
  previous_decision: FormulaReviewDecision | null
  new_decision: FormulaReviewDecision
  notes: string
  reviewer: string | null
  changed_at_utc: string
}

export interface FormulaGroupReviewsResponse {
  group_id: string
  reviews: FormulaGroupReviewRecord[]
  history: FormulaGroupReviewHistoryEntry[]
}

export async function getFormulaGroupReviews(
  groupId: string
): Promise<FormulaGroupReviewsResponse> {
  return fetchJson(`/api/v1/formula-errors/groups/${encodeURIComponent(groupId)}/reviews`)
}

export async function createFormulaGroupReview(
  groupId: string,
  payload: { decision: FormulaReviewDecision; notes: string; reviewer?: string | null }
): Promise<FormulaGroupReviewRecord> {
  return fetchJson(`/api/v1/formula-errors/groups/${encodeURIComponent(groupId)}/reviews`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export interface FormulaErrorReviewSummary {
  total_groups: number
  pending_review: number
  reviewed: number
  by_decision: Record<FormulaReviewDecision, number>
}

export async function getFormulaErrorReviewSummary(): Promise<FormulaErrorReviewSummary> {
  return fetchJson('/api/v1/formula-errors/reviews/summary')
}

export async function updateFormulaGroupReview(
  reviewId: string,
  payload: { decision: FormulaReviewDecision; notes?: string | null; reviewer?: string | null }
): Promise<FormulaGroupReviewRecord> {
  return fetchJson(`/api/v1/formula-errors/reviews/${encodeURIComponent(reviewId)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export type RegistryProjectStatus = 'Active' | 'Completed' | 'Archived'

export interface ProjectRecord {
  project_id: string
  project_name: string
  dpr_identifier: string
  description: string
  status: RegistryProjectStatus
  dataset_ref: string
  created_at_utc: string
  updated_at_utc: string
}

export interface ProjectsListResponse {
  projects: ProjectRecord[]
  active_project_id: string | null
}

export async function fetchProjects(): Promise<ProjectsListResponse> {
  return fetchJson<ProjectsListResponse>('/api/v1/projects')
}

export async function createProject(payload: {
  project_id?: string
  project_name: string
  dpr_identifier: string
  description?: string
  dataset_ref?: string
}): Promise<ProjectRecord> {
  return fetchJson<ProjectRecord>('/api/v1/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function selectProject(projectId: string): Promise<ProjectsListResponse> {
  const res = await fetchJson<ProjectsListResponse>(
    `/api/v1/projects/${encodeURIComponent(projectId)}/select`,
    { method: 'POST' },
  )
  setActiveProjectId(res.active_project_id)
  return res
}

export async function archiveProject(projectId: string): Promise<ProjectRecord> {
  return fetchJson<ProjectRecord>(`/api/v1/projects/${encodeURIComponent(projectId)}/archive`, {
    method: 'POST',
  })
}

export type AIObservationReviewDecision =
  | 'accepted'
  | 'rejected'
  | 'needs_clarification'
  | 'deferred'

export interface AIObservation {
  observation_id: string
  project_id: string | null
  document_id: string
  observation_type: string
  extracted_value: unknown
  source_document: string
  source_page: number | null
  source_sheet: string | null
  source_cell_or_range: string | null
  supporting_evidence: string
  model_confidence: number | null
  verification_status: 'unverified'
  model_provider: string
  model_name: string
  created_at: string
}

export interface AIObservationReviewRecord {
  observation_id: string
  project_id: string | null
  decision: AIObservationReviewDecision
  notes: string
  reviewer: string | null
  updated_at_utc: string
}

export interface AIObservationReviewHistoryEntry {
  history_id: string
  observation_id: string
  previous_decision: AIObservationReviewDecision | null
  new_decision: AIObservationReviewDecision
  notes: string
  reviewer: string | null
  changed_at_utc: string
}

export interface AIObservationDetailResponse {
  observation: AIObservation
  review: AIObservationReviewRecord | null
  history: AIObservationReviewHistoryEntry[]
}

export async function fetchAIObservations(): Promise<AIObservation[]> {
  return fetchJson<AIObservation[]>('/api/v1/ai/observations')
}

export async function fetchAIObservationDetail(observationId: string): Promise<AIObservationDetailResponse> {
  return fetchJson<AIObservationDetailResponse>(`/api/v1/ai/observations/${encodeURIComponent(observationId)}`)
}

export async function submitAIObservationReview(
  observationId: string,
  payload: { decision: AIObservationReviewDecision; notes: string; reviewer?: string | null }
): Promise<AIObservationDetailResponse> {
  return fetchJson<AIObservationDetailResponse>(
    `/api/v1/ai/observations/${encodeURIComponent(observationId)}/review`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }
  )
}

export interface MatchingSourceRef {
  document_id: string
  file_name: string
  relative_path: string
  file_format: string
  reference: string
  source_locator?: {
    page?: number | null
    table_index?: number | null
    sheet?: string | null
    cell?: string | null
    bbox?: number[] | null
  }
  confidence?: number | null
  extraction_method?: string | null
}

export interface SourceClaim {
  claim_id: string
  source_category?: string | null
  source_file?: string | null
  raw_name?: string | null
  normalized_name?: string | null
  raw_chainage?: string | null
  canonical_chainage_m?: number | null
  raw_dimensions?: string | null
  span_count?: number | null
  span_length_m?: number | null
  quantity?: number | null
  unit?: string | null
  doc_ref?: MatchingSourceRef | null
}

export interface EntityConflict {
  conflict_id: string
  field: string
  claim_ids: string[]
  status: string
  description: string
  difference?: number | null
  unit?: string | null
}

export interface MatchingEntityItem {
  entity_id: string
  entity_type: string
  classification: string
  match_score: number | null
  confidence_factors: Record<string, number | string | null>
  left_summary: string
  right_summary: string | null
  normalized_chainage_diff_m: number | null
  effective_tolerance_m: number | null
  source_references: MatchingSourceRef[]
  conflict_status: string
  overall_status?: string | null
  claims?: SourceClaim[]
  conflicts?: EntityConflict[]
  alternative_candidates?: string[]
  ambiguity_reasons: string[]
}

export interface MatchingEntitiesResponse {
  report_available: boolean
  total: number
  items: MatchingEntityItem[]
}

export interface AmbiguousMatchItem {
  match_id: string
  entity_kind: string
  classification: string
  left_entity_id: string
  right_entity_id: string | null
  left_summary: string
  right_summary: string | null
  left_sources: MatchingSourceRef[]
  right_sources: MatchingSourceRef[]
  normalized_chainage_diff_m: number | null
  effective_tolerance_m: number | null
  match_score: number | null
  confidence_factors: Record<string, number | string | null>
  candidate_alternatives: string[]
  match_reasons: string[]
  ambiguity_reasons: string[]
}

export interface AmbiguousMatchesResponse {
  report_available: boolean
  total: number
  candidate_scores_available: boolean
  items: AmbiguousMatchItem[]
}

export async function fetchMatchingEntities(): Promise<MatchingEntitiesResponse> {
  return fetchJson<MatchingEntitiesResponse>('/api/v1/matching/entities')
}

export async function fetchAmbiguousMatches(): Promise<AmbiguousMatchesResponse> {
  return fetchJson<AmbiguousMatchesResponse>('/api/v1/matching/ambiguous')
}
