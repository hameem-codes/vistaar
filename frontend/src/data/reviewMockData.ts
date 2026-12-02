import { MockSeverity } from './findingsMockData'

export type ReviewDecisionOption = 'Accept' | 'Reject' | 'Investigate'

export interface ComparisonRow {
  field: string
  extractedValue: string
  expectedValue: string
  status: 'Missing' | 'Mismatch' | 'Match'
}

export interface MockActivityEntry {
  id: string
  event: string
  actor: string
  timestamp: string
}

export interface MockDecisionRecord {
  id: string
  previousDecision: string
  currentDecision: string
  reviewer: string
  timestamp: string
  remarks: string
}

export interface MockReviewFinding {
  id: string
  title: string
  description: string
  severity: MockSeverity
  checkCategory: string
  decisionStatus: ReviewDecisionOption | 'Pending'
  sourceDocument: string
  referencedPage: number
  totalPages: number
  mockDocumentExcerpt: string[]
  comparisonRows: ComparisonRow[]
  ruleCode: string
  ruleReference: string
  ruleClause: string
  ruleExplanation: string
  findingExplanation: string
  structureType: string
  span: string
  activity: MockActivityEntry[]
  decisionTracking: MockDecisionRecord[]
}

// Illustrative NH-753B demonstration records only — not live backend validation results.
export const INITIAL_REVIEW_FINDINGS: MockReviewFinding[] = [
  {
    id: 'CP002',
    title: 'Missing structure details',
    description:
      'Structure specifications (type, span arrangement, foundation and superstructure details) are not available in the DPR.',
    severity: 'Critical',
    checkCategory: 'Completeness',
    decisionStatus: 'Pending',
    sourceDocument: 'NH 753B Draft DPR (Main Report)-R1.pdf',
    referencedPage: 32,
    totalPages: 77,
    mockDocumentExcerpt: [
      '6.5. Design of Structures — Major Bridge at Ch. 124+400: Preliminary hydraulic sizing completed; detailed GAD and foundation bore-log annexure pending.',
      'Table 6-4: Proposed Major Bridges — Span arrangement and superstructure type to be confirmed with Drawing Volume.',
      '6.6. Intersections and Grade Separators — Standard IRC:SP:84-2019 clearances apply.',
    ],
    comparisonRows: [
      { field: 'Structure type', extractedValue: '— (Missing)', expectedValue: 'Major Bridge (MJB)', status: 'Missing' },
      { field: 'Span (m)', extractedValue: '— (Missing)', expectedValue: '3 × 30.0 m', status: 'Missing' },
      { field: 'Foundation details', extractedValue: 'Pending bore-log', expectedValue: 'Open / Pile Foundation', status: 'Mismatch' },
      { field: 'Superstructure details', extractedValue: '— (Missing)', expectedValue: 'PSC Girder + Deck Slab', status: 'Missing' },
    ],
    ruleCode: 'CP002 — Structure Completeness (Demo)',
    ruleReference: 'IRC:SP:84-2019 / MoRTH DPR Guidelines (Illustrative)',
    ruleClause: 'Clause 7.1 & Annexure-II',
    ruleExplanation: 'Requires complete structural type, span arrangement, foundation and superstructure specifications.',
    findingExplanation:
      'Generated because the Draft DPR structure summary at Ch. 124+400 omits foundation and superstructure details.',
    structureType: 'Major Bridge (MJB)',
    span: '3 × 30.0 m',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
      { id: 'a2', event: 'Queued for officer review', actor: 'System', timestamp: '02 Dec 2026, 14:11' },
    ],
    decisionTracking: [],
  },
  {
    id: 'CP001',
    title: 'Missing schedule drawing',
    description: 'Required General Arrangement Drawing for Netrang flyover is not indexed in the drawing volume.',
    severity: 'Critical',
    checkCategory: 'Completeness',
    decisionStatus: 'Pending',
    sourceDocument: 'Schedule B (NH-753B).pdf',
    referencedPage: 13,
    totalPages: 61,
    mockDocumentExcerpt: [
      '2.9.8 Flyovers — Proposed 2-Lane Flyover at Netrang Junction (Ch. 148+990).',
      'Annexure-III: Drawing Volume reference GAD-FL-02 not found in uploaded drawing index.',
    ],
    comparisonRows: [
      { field: 'Drawing Ref', extractedValue: '— (Missing)', expectedValue: 'GAD-FL-02', status: 'Missing' },
      { field: 'Chainage', extractedValue: '148+990', expectedValue: '148+990', status: 'Match' },
    ],
    ruleCode: 'CP001 — Drawing Completeness (Demo)',
    ruleReference: 'NHAI HAM Model Concession Agreement (Illustrative)',
    ruleClause: 'Schedule B, Annexure-III',
    ruleExplanation: 'All grade-separated structures in Schedule B must reference an indexed GAD.',
    findingExplanation: 'Schedule B lists the Netrang flyover without a matching drawing sheet index.',
    structureType: 'Flyover',
    span: '4×35 + 8×30 m',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
  {
    id: 'CP003',
    title: 'BOQ mapping incomplete',
    description: 'RECAP (HAM) lump-sum sub-estimates do not map 1:1 to individual Schedule B structure counts.',
    severity: 'Major',
    checkCategory: 'BOQ',
    decisionStatus: 'Pending',
    sourceDocument: 'Cost Estimate - Road works (R4) (15.09.2026).xlsx',
    referencedPage: 1,
    totalPages: 74,
    mockDocumentExcerpt: [
      'RECAP (HAM): Sub Estimate No. 9A Major Bridges = Rs. 54.22 Cr (Quantity: N/A).',
      'Sub Estimate No. 7 is omitted between Sub Estimate No. 6 and No. 8.',
    ],
    comparisonRows: [
      { field: 'Sub Estimate 9A Qty', extractedValue: '— (Lump Sum)', expectedValue: 'Per-structure Nos.', status: 'Missing' },
      { field: 'Sub Estimate 7', extractedValue: 'Omitted', expectedValue: 'Sequential numbering', status: 'Mismatch' },
    ],
    ruleCode: 'BQ003 — BOQ vs Schedule (Demo)',
    ruleReference: 'MoRTH Standard Data Book (Illustrative)',
    ruleClause: 'Section 100–3000',
    ruleExplanation: 'BOQ structure quantities should reconcile with Schedule B structure counts.',
    findingExplanation: 'RECAP (HAM) provides lump-sum amounts without explicit per-structure quantities.',
    structureType: 'Major & Minor Bridges',
    span: 'Various',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
  {
    id: 'CH001',
    title: 'Chainage gap detected',
    description: 'Illustrative chainage discontinuity detected between Ch. 131+200 and Ch. 131+420.',
    severity: 'Major',
    checkCategory: 'Chainage',
    decisionStatus: 'Pending',
    sourceDocument: 'TCS Schedule NH-753B (02-09-2026).pdf',
    referencedPage: 2,
    totalPages: 5,
    mockDocumentExcerpt: [
      'Segment 35: 131+060 to 131+200 (140 m) — TCS-10.',
      'Segment 36: 131+420 to 131+800 (380 m) — TCS-1.',
    ],
    comparisonRows: [
      { field: 'Prev End Chainage', extractedValue: '131+200', expectedValue: '131+420', status: 'Mismatch' },
      { field: 'Gap Length', extractedValue: '220 m', expectedValue: '0 m', status: 'Mismatch' },
    ],
    ruleCode: 'CH001 — Chainage Continuity (Demo)',
    ruleReference: 'IRC:SP:84-2019 (Illustrative)',
    ruleClause: 'Clause 2.1',
    ruleExplanation: 'Consecutive main-carriageway TCS segments must be contiguous without gaps.',
    findingExplanation: 'A 220 m gap exists between Segment 35 end and Segment 36 start in this mock scenario.',
    structureType: 'Main Carriageway',
    span: '220 m gap',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
  {
    id: 'CP004',
    title: 'Missing chainage information',
    description: 'KMZ alignment ends at 172+898 instead of 172+900.',
    severity: 'Major',
    checkCategory: 'Chainage',
    decisionStatus: 'Pending',
    sourceDocument: 'NH-753B Alignment R11.kmz',
    referencedPage: 1,
    totalPages: 1,
    mockDocumentExcerpt: [
      'Last KML Point Placemark: 172+898 (Lon: 73.241, Lat: 21.632).',
      'Schedule B Design End Chainage: 172+900.',
    ],
    comparisonRows: [
      { field: 'KMZ End Chainage', extractedValue: '172+898', expectedValue: '172+900', status: 'Mismatch' },
    ],
    ruleCode: 'CH003 — Alignment Limits (Demo)',
    ruleReference: 'Schedule A / Schedule B (Illustrative)',
    ruleClause: 'Annex-I',
    ruleExplanation: 'KMZ alignment endpoints should match design start and end chainages.',
    findingExplanation: 'KMZ placemark sequence terminates 2 m short of Schedule B design end chainage.',
    structureType: 'Alignment',
    span: '56,228 m',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
  {
    id: 'XD001',
    title: 'Structure span mismatch',
    description: 'Flyover at Ch. 148+990 has composite span 4X35+8X30m in Plan & Profile vs Schedule B.',
    severity: 'Major',
    checkCategory: 'Cross-document',
    decisionStatus: 'Pending',
    sourceDocument: 'NH 753B - Plan & Profile.pdf',
    referencedPage: 42,
    totalPages: 83,
    mockDocumentExcerpt: [
      'Plan & Profile Sheet 42: TYPE: FLYOVER | CHAINAGE: 148+990 | SPAN: 4X35+8X30m.',
      'Schedule B p. 13: Netrang Flyover span entry requires reconciliation.',
    ],
    comparisonRows: [
      { field: 'Plan & Profile Span', extractedValue: '4×35 + 8×30 m', expectedValue: '4×35 + 8×30 m', status: 'Match' },
      { field: 'Schedule B Span', extractedValue: '4×35 m (partial)', expectedValue: '4×35 + 8×30 m', status: 'Mismatch' },
    ],
    ruleCode: 'XD001 — Span Consistency (Demo)',
    ruleReference: 'IRC:SP:84-2019 (Illustrative)',
    ruleClause: 'Clause 7.3',
    ruleExplanation: 'Structure span arrangements must match across Plan & Profile and Schedule B.',
    findingExplanation: 'Composite span notation in Plan & Profile was only partially matched in Schedule B.',
    structureType: 'Flyover',
    span: '4×35 + 8×30 m',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
  {
    id: 'BQ001',
    title: 'BOQ arithmetic mismatch',
    description: 'Quantity × Rate does not equal Amount on ABS Retaining row 6.',
    severity: 'Minor',
    checkCategory: 'BOQ',
    decisionStatus: 'Pending',
    sourceDocument: 'Cost Estimate - Road works (R4) (15.09.2026).xlsx',
    referencedPage: 6,
    totalPages: 74,
    mockDocumentExcerpt: [
      'Sheet: ABS Retaining. | Row 6: Desc="5", Qty=2.0, Rate=6.0, Amount=7.0.',
      'Expected Qty × Rate = 12.0 (likely column-index row artifact).',
    ],
    comparisonRows: [
      { field: 'Qty × Rate', extractedValue: '2.0 × 6.0 = 12.0', expectedValue: '12.0', status: 'Match' },
      { field: 'Extracted Amount', extractedValue: '7.0', expectedValue: '12.0', status: 'Mismatch' },
    ],
    ruleCode: 'BQ001 — Arithmetic Check (Demo)',
    ruleReference: 'CPWD / MoRTH Estimate Rules (Illustrative)',
    ruleClause: 'Abstract Sheet Audit',
    ruleExplanation: 'Verifies Quantity × Rate == Amount on numeric BOQ rows.',
    findingExplanation: 'Row 6 appears to be a column-numbering row parsed as a BOQ item.',
    structureType: 'Retaining Wall',
    span: 'N/A',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
  {
    id: 'IRC001',
    title: 'IRC compliance check',
    description: 'Verify VUP horizontal clearance meets 20.0 m minimum per IRC:SP:84-2019.',
    severity: 'Advisory',
    checkCategory: 'IRC Compliance',
    decisionStatus: 'Pending',
    sourceDocument: 'Schedule D (NH-753B).pdf',
    referencedPage: 2,
    totalPages: 12,
    mockDocumentExcerpt: [
      'Schedule D p. 2: Four laning shall conform to IRC:SP:84-2019.',
      'Schedule B p. 7 Table 1: VUP Horizontal Clearance = 20.00 m, Vertical = 5.50 m.',
    ],
    comparisonRows: [
      { field: 'Horizontal Clearance', extractedValue: '20.00 m', expectedValue: '>= 20.00 m', status: 'Match' },
      { field: 'Vertical Clearance', extractedValue: '5.50 m', expectedValue: '>= 5.50 m', status: 'Match' },
    ],
    ruleCode: 'IRC001 — Underpass Clearance (Demo)',
    ruleReference: 'IRC:SP:84-2019 (Schedule D p.2 & Schedule B p.7)',
    ruleClause: 'Table 1 / Clause 2.9.2',
    ruleExplanation: 'VUPs must provide at least 20.0 m horizontal and 5.50 m vertical clearance.',
    findingExplanation: 'Advisory verification confirming VUP clear spans against IRC:SP:84-2019.',
    structureType: 'VUP',
    span: '1 × 20.0 m',
    activity: [
      { id: 'a1', event: 'Finding created', actor: 'Vistaar Engine (Demo)', timestamp: '02 Dec 2026, 14:10' },
    ],
    decisionTracking: [],
  },
]
