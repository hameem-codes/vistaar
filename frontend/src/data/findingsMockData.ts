export type MockSeverity = 'Critical' | 'Major' | 'Minor' | 'Advisory'
export type MockStatus = 'Confirmed' | 'Unverified'

export interface MockSourceReference {
  documentName: string
  location: string
}

export interface MockFinding {
  id: string
  title: string
  shortDescription: string
  fullDescription: string
  severity: MockSeverity
  status: MockStatus
  reviewLabel?: string
  checkCategory: string
  primarySource: MockSourceReference
  sourceReferences: MockSourceReference[]
  suggestedActions: string[]
}

// Illustrative NH-753B-themed frontend mock records for UI demonstration only.
export const INITIAL_MOCK_FINDINGS: MockFinding[] = [
  {
    id: 'CP002',
    title: 'Missing structure details',
    shortDescription: 'Structure specifications not found in DPR.',
    fullDescription:
      'Structure specifications (type, span arrangement, foundation and superstructure details) are incomplete for the major bridge at Ch. 124+400.',
    severity: 'Critical',
    status: 'Confirmed',
    checkCategory: 'Completeness',
    primarySource: {
      documentName: 'NH 753B Draft DPR (Main Report)-R1.pdf',
      location: 'p. 32 – 34',
    },
    sourceReferences: [
      { documentName: 'NH 753B Draft DPR (Main Report)-R1.pdf', location: 'p. 32 – 34' },
      { documentName: 'NH 753B - Plan & Profile.pdf', location: 'Sheet 14' },
    ],
    suggestedActions: [
      'Provide complete structure drawings with general arrangement and detailed sections.',
      'Include specifications for foundation, substructure and superstructure.',
      'Update the DPR and resubmit for validation.',
    ],
  },
  {
    id: 'CP001',
    title: 'Missing schedule drawing',
    shortDescription: 'Required schedule drawing for major structure.',
    fullDescription:
      'Schedule B references a General Arrangement Drawing for the Netrang flyover at Ch. 148+990 that is not indexed in the drawing volume.',
    severity: 'Critical',
    status: 'Unverified',
    checkCategory: 'Completeness',
    primarySource: {
      documentName: 'Schedule B (NH-753B).pdf',
      location: 'p. 13 – 14',
    },
    sourceReferences: [
      { documentName: 'Schedule B (NH-753B).pdf', location: 'p. 13 – 14' },
      { documentName: 'NH 753B - Plan & Profile.pdf', location: 'Sheet 41' },
    ],
    suggestedActions: [
      'Attach the missing General Arrangement Drawing to the Drawing Volume.',
      'Verify drawing cross-reference number in Schedule B Annexure-III.',
    ],
  },
  {
    id: 'CP003',
    title: 'BOQ mapping incomplete',
    shortDescription: 'Items in drawings not mapped to BOQ.',
    fullDescription:
      'Sub-estimate lump-sum provisions in RECAP (HAM) do not map 1:1 to individual culvert and minor bridge quantities listed in Schedule B.',
    severity: 'Major',
    status: 'Confirmed',
    checkCategory: 'BOQ',
    primarySource: {
      documentName: 'Cost Estimate - Road works (R4) (15.09.2026).xlsx',
      location: 'Sheet: RECAP (HAM)',
    },
    sourceReferences: [
      { documentName: 'Cost Estimate - Road works (R4) (15.09.2026).xlsx', location: 'Sheet: RECAP (HAM)' },
      { documentName: 'Schedule B (NH-753B).pdf', location: 'p. 34 – 37' },
    ],
    suggestedActions: [
      'Map each Schedule B structure group to its corresponding BOQ sub-estimate.',
      'Confirm whether Sub Estimate No. 7 was intentionally omitted or renumbered.',
    ],
  },
  {
    id: 'CH001',
    title: 'Chainage gap detected',
    shortDescription: 'A discontinuity found between Ch. 131+200 – 131+420.',
    fullDescription:
      'Illustrative chainage discontinuity detected between consecutive TCS segments at the Dediapada approach transition.',
    severity: 'Major',
    status: 'Confirmed',
    checkCategory: 'Chainage',
    primarySource: {
      documentName: 'TCS Schedule NH-753B (02-09-2026).pdf',
      location: 'p. 2',
    },
    sourceReferences: [
      { documentName: 'TCS Schedule NH-753B (02-09-2026).pdf', location: 'p. 2' },
      { documentName: 'Schedule B (NH-753B).pdf', location: 'p. 15' },
    ],
    suggestedActions: [
      'Verify whether the 220 m interval corresponds to a grade-separated structure.',
      'Align TCS Schedule and Schedule B segment boundaries.',
    ],
  },
  {
    id: 'CP004',
    title: 'Missing chainage information',
    shortDescription: 'Chainage not specified for 2 structures.',
    fullDescription:
      'Two KMZ alignment placemarks near the GJ/MH border lack explicit chainage stationing labels in their KML attributes.',
    severity: 'Major',
    status: 'Unverified',
    checkCategory: 'Chainage',
    primarySource: {
      documentName: 'NH-753B Alignment R11.kmz',
      location: 'Placemark 568–569',
    },
    sourceReferences: [
      { documentName: 'NH-753B Alignment R11.kmz', location: 'Placemark 568–569' },
    ],
    suggestedActions: [
      'Export clean centerline polyline with 100 m chainage markers up to 172+900.',
      'Remove AutoCAD block-reference tick marks from KMZ export.',
    ],
  },
  {
    id: 'XD001',
    title: 'Structure span mismatch',
    shortDescription: 'Flyover span differs between Plan & Profile and Schedule B.',
    fullDescription:
      'Composite flyover span notation 4X35+8X30m at Ch. 148+990 in Plan & Profile conflicts with the simplified span entry in Schedule B.',
    severity: 'Major',
    status: 'Unverified',
    checkCategory: 'Cross-document',
    primarySource: {
      documentName: 'NH 753B - Plan & Profile.pdf',
      location: 'p. 42',
    },
    sourceReferences: [
      { documentName: 'NH 753B - Plan & Profile.pdf', location: 'p. 42' },
      { documentName: 'Schedule B (NH-753B).pdf', location: 'p. 13' },
    ],
    suggestedActions: [
      'Reconcile composite span notation (4X35+8X30m) across Plan & Profile and Schedule B.',
      'Confirm total viaduct length in both documents.',
    ],
  },
  {
    id: 'BQ001',
    title: 'BOQ arithmetic mismatch',
    shortDescription: 'Quantity × Rate does not equal Amount.',
    fullDescription:
      'Row 6 in ABS Retaining shows Quantity 2.0 × Rate 6.0 = 12.0, whereas extracted Amount is 7.0 (requires verification against column-index rows).',
    severity: 'Minor',
    status: 'Confirmed',
    checkCategory: 'BOQ',
    primarySource: {
      documentName: 'Cost Estimate - Road works (R4) (15.09.2026).xlsx',
      location: 'Sheet: ABS Retaining.',
    },
    sourceReferences: [
      { documentName: 'Cost Estimate - Road works (R4) (15.09.2026).xlsx', location: 'Sheet: ABS Retaining.' },
    ],
    suggestedActions: [
      'Verify whether row 6 is a column-numbering header row or a data row.',
      'Recalculate and lock formula cells in the Cost Estimate workbook.',
    ],
  },
  {
    id: 'IRC001',
    title: 'IRC compliance — underpass clearance',
    shortDescription: 'VUP horizontal clearance check against IRC:SP:84-2019.',
    fullDescription:
      'Advisory check verifying that proposed VUP structures maintain at least 20.0 m horizontal clearance per IRC:SP:84-2019 and Schedule B Table 1.',
    severity: 'Advisory',
    status: 'Unverified',
    checkCategory: 'IRC Compliance',
    primarySource: {
      documentName: 'Schedule D (NH-753B).pdf',
      location: 'p. 2',
    },
    sourceReferences: [
      { documentName: 'Schedule D (NH-753B).pdf', location: 'p. 2' },
      { documentName: 'Schedule B (NH-753B).pdf', location: 'p. 7' },
    ],
    suggestedActions: [
      'Confirm minimum 20.0 m horizontal and 5.5 m vertical clearance on all VUP drawings.',
    ],
  },
]
