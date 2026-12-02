import { useMemo, useState } from 'react';
import {
  Folder,
  Plus,
  Search,
  SlidersHorizontal,
  ChevronRight,
  ChevronLeft,
  ExternalLink,
  MoreHorizontal,
  X,
} from 'lucide-react';
import {
  INITIAL_DEMO_PROJECTS,
  type DemoProject,
  type ProjectStatus,
} from '../data/projectsDemoData';
import type { NavTabId } from '../components/Sidebar';

interface ProjectsPageProps {
  onOpenProject: (tab: NavTabId) => void;
}

type StatusTab = 'All' | ProjectStatus;
type SortBy = 'last_updated' | 'name' | 'progress';

const PAGE_SIZE = 6;

function statusBadgeClasses(status: ProjectStatus) {
  if (status === 'Active') {
    return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
  }
  if (status === 'Completed') {
    return 'bg-[#1E2026] text-zinc-200 border-[#2D3039]';
  }
  return 'bg-[#181A1F] text-zinc-400 border-[#282B33]';
}

export function ProjectsPage({ onOpenProject }: ProjectsPageProps) {
  const [projects, setProjects] = useState<DemoProject[]>(INITIAL_DEMO_PROJECTS);
  const [statusTab, setStatusTab] = useState<StatusTab>('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<SortBy>('last_updated');
  const [showFilters, setShowFilters] = useState(false);
  const [extractionFilter, setExtractionFilter] = useState<string>('all');
  const [validationFilter, setValidationFilter] = useState<string>('all');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [page, setPage] = useState(1);
  const [openMenuId, setOpenMenuId] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

  // Create Project Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [formName, setFormName] = useState('');
  const [formId, setFormId] = useState('');
  const [formHighway, setFormHighway] = useState('');
  const [formCorridor, setFormCorridor] = useState('');
  const [formState, setFormState] = useState('');
  const [formLength, setFormLength] = useState('');
  const [formVersion, setFormVersion] = useState('v1.0');
  const [formDescription, setFormDescription] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const counts = useMemo(() => {
    return {
      All: projects.length,
      Active: projects.filter((p) => p.status === 'Active').length,
      Draft: projects.filter((p) => p.status === 'Draft').length,
      Completed: projects.filter((p) => p.status === 'Completed').length,
      Archived: projects.filter((p) => p.status === 'Archived').length,
    };
  }, [projects]);

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = projects.filter((p) => {
      if (statusTab !== 'All' && p.status !== statusTab) return false;
      if (extractionFilter !== 'all' && p.extraction !== extractionFilter) return false;
      if (validationFilter !== 'all' && p.validation !== validationFilter) return false;
      if (
        q &&
        !p.name.toLowerCase().includes(q) &&
        !p.corridor.toLowerCase().includes(q) &&
        !p.id.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });

    return [...list].sort((a, b) => {
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      if (sortBy === 'progress') return b.progress - a.progress;
      return b.lastUpdatedSortKey - a.lastUpdatedSortKey;
    });
  }, [projects, statusTab, searchQuery, sortBy, extractionFilter, validationFilter]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paged = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);
  const startIdx = filtered.length === 0 ? 0 : (safePage - 1) * PAGE_SIZE + 1;
  const endIdx = Math.min(safePage * PAGE_SIZE, filtered.length);

  const recentThree = projects.slice(0, 3);

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  };

  const toggleSelectAll = () => {
    const visibleIds = paged.map((p) => p.id);
    const allSelected =
      visibleIds.length > 0 && visibleIds.every((id) => selectedIds.includes(id));
    if (allSelected) {
      setSelectedIds((prev) => prev.filter((id) => !visibleIds.includes(id)));
    } else {
      setSelectedIds((prev) => Array.from(new Set([...prev, ...visibleIds])));
    }
  };

  const handleCreateProject = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formName.trim() || !formId.trim()) {
      setFormError('Project Name and Project ID are required.');
      return;
    }
    const newProj: DemoProject = {
      id: formId.trim(),
      name: formName.trim(),
      corridor: formCorridor.trim() || 'Corridor not specified',
      dprVersion: formVersion.trim() || 'v1.0',
      status: 'Draft',
      progress: 0,
      documentsUploaded: 0,
      documentsExpected: 4,
      extraction: 'Pending',
      validation: 'Not Started',
      findingsConfirmed: null,
      findingsUnverified: null,
      lastUpdated: 'Just now',
      lastUpdatedSortKey: Date.now(),
      highwayNumber: formHighway.trim(),
      state: formState.trim(),
      lengthKm: formLength.trim(),
      description: formDescription.trim(),
    };
    setProjects((prev) => [newProj, ...prev]);
    setModalOpen(false);
    setFormName('');
    setFormId('');
    setFormHighway('');
    setFormCorridor('');
    setFormState('');
    setFormLength('');
    setFormVersion('v1.0');
    setFormDescription('');
    setFormError(null);
    setPage(1);
    setBanner(`Created demo project "${newProj.name}" (local session state).`);
  };

  return (
    <div className="px-7 py-6 space-y-5">
      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            PROJECTS
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">
            Projects
          </h1>
          <p className="mt-1 text-sm text-zinc-400">
            Manage DPR projects, track progress and run validation.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-2 rounded-lg bg-[#E4F222] px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90 cursor-pointer"
        >
          <Plus className="h-3.5 w-3.5" />
          Create Project
        </button>
      </div>

      {banner && (
        <div className="flex items-center justify-between rounded-lg border border-[#22252A] bg-[#14161A] px-4 py-2 text-xs text-zinc-200">
          <span>{banner}</span>
          <button
            type="button"
            onClick={() => setBanner(null)}
            className="text-zinc-400 hover:text-white"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Recently Accessed */}
      <section className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-medium text-white">Recently Accessed</h2>
            <span className="rounded border border-[#22252A] bg-[#0F1114] px-2 py-0.5 text-[10px] text-zinc-400">
              Demo Data
            </span>
          </div>
          <button
            type="button"
            onClick={() => {
              setStatusTab('All');
              setSearchQuery('');
              setPage(1);
            }}
            className="text-xs text-zinc-400 hover:text-white cursor-pointer"
          >
            View all &rarr;
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {recentThree.map((proj) => (
            <button
              key={proj.id}
              type="button"
              onClick={() => onOpenProject('overview')}
              className="flex items-center justify-between rounded-lg border border-[#22252A] bg-[#0F1114] p-3.5 text-left transition-colors hover:border-zinc-600 cursor-pointer"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-[#22252A] bg-[#14161A]">
                  <Folder className="h-4 w-4 text-zinc-400" />
                </div>
                <div className="min-w-0">
                  <div className="truncate text-xs font-medium text-white">
                    {proj.name}
                  </div>
                  <div className="mt-0.5 text-[11px] text-zinc-500">
                    Last opened {proj.lastUpdated}
                  </div>
                </div>
              </div>
              <ChevronRight className="h-4 w-4 shrink-0 text-zinc-500" />
            </button>
          ))}
        </div>
      </section>

      {/* Status Tabs */}
      <div className="flex flex-wrap items-center gap-6 border-b border-[#22252A] text-xs">
        {(['All', 'Active', 'Draft', 'Completed', 'Archived'] as StatusTab[]).map(
          (tab) => {
            const active = statusTab === tab;
            return (
              <button
                key={tab}
                type="button"
                onClick={() => {
                  setStatusTab(tab);
                  setPage(1);
                }}
                className={`flex items-center gap-2 border-b-2 pb-2.5 font-medium transition-colors cursor-pointer ${
                  active
                    ? 'border-white text-white'
                    : 'border-transparent text-zinc-400 hover:text-zinc-200'
                }`}
              >
                <span>{tab}</span>
                <span className="text-[11px] text-zinc-500">{counts[tab]}</span>
              </button>
            );
          },
        )}
      </div>

      {/* All Projects Table */}
      <section className="rounded-xl border border-[#22252A] bg-[#14161A] overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#22252A] px-5 py-3.5">
          <h2 className="text-sm font-medium text-white">All Projects</h2>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-zinc-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  setPage(1);
                }}
                placeholder="Search projects..."
                className="h-8 w-48 rounded-lg border border-[#22252A] bg-[#0B0D10] pl-8 pr-3 text-xs text-zinc-200 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
              />
            </div>

            <button
              type="button"
              onClick={() => setShowFilters((prev) => !prev)}
              className={`inline-flex h-8 items-center gap-1.5 rounded-lg border px-3 text-xs font-medium transition-colors cursor-pointer ${
                showFilters
                  ? 'border-zinc-600 bg-[#1B1E24] text-white'
                  : 'border-[#22252A] bg-[#0F1114] text-zinc-300 hover:border-zinc-600'
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Filters
            </button>

            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortBy)}
              className="h-8 rounded-lg border border-[#22252A] bg-[#0F1114] px-2.5 text-xs text-zinc-300 focus:border-zinc-600 focus:outline-none"
            >
              <option value="last_updated">Sort: Last updated</option>
              <option value="name">Sort: Name</option>
              <option value="progress">Sort: Progress</option>
            </select>
          </div>
        </div>

        {showFilters && (
          <div className="flex flex-wrap items-center gap-3 border-b border-[#22252A] bg-[#0F1114] px-5 py-2.5 text-xs">
            <select
              value={extractionFilter}
              onChange={(e) => {
                setExtractionFilter(e.target.value);
                setPage(1);
              }}
              className="h-7 rounded border border-[#22252A] bg-[#14161A] px-2 text-xs text-zinc-300"
            >
              <option value="all">Extraction: All</option>
              <option value="Completed">Completed</option>
              <option value="In Progress">In Progress</option>
              <option value="Pending">Pending</option>
            </select>

            <select
              value={validationFilter}
              onChange={(e) => {
                setValidationFilter(e.target.value);
                setPage(1);
              }}
              className="h-7 rounded border border-[#22252A] bg-[#14161A] px-2 text-xs text-zinc-300"
            >
              <option value="all">Validation: All</option>
              <option value="Completed">Completed</option>
              <option value="In Review">In Review</option>
              <option value="Not Started">Not Started</option>
            </select>
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#22252A] bg-[#0F1114] text-[11px] text-zinc-500">
              <tr>
                <th className="w-10 px-4 py-3">
                  <input
                    type="checkbox"
                    checked={
                      paged.length > 0 &&
                      paged.every((p) => selectedIds.includes(p.id))
                    }
                    onChange={toggleSelectAll}
                    className="h-3.5 w-3.5 rounded border-zinc-600 bg-[#0F1114] accent-white"
                  />
                </th>
                <th className="px-3 py-3 font-medium">Project</th>
                <th className="px-3 py-3 font-medium">Status</th>
                <th className="px-3 py-3 font-medium">Progress</th>
                <th className="px-3 py-3 font-medium">Documents</th>
                <th className="px-3 py-3 font-medium">Extraction</th>
                <th className="px-3 py-3 font-medium">Validation</th>
                <th className="px-3 py-3 font-medium">Findings (C / U)</th>
                <th className="px-3 py-3 font-medium">Last Updated</th>
                <th className="px-4 py-3 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#22252A]">
              {paged.length === 0 ? (
                <tr>
                  <td colSpan={10} className="px-5 py-10 text-center text-zinc-500">
                    No projects match the current filters.
                  </td>
                </tr>
              ) : (
                paged.map((proj) => (
                  <tr
                    key={proj.id}
                    className="hover:bg-[#191C22] transition-colors"
                  >
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(proj.id)}
                        onChange={() => toggleSelect(proj.id)}
                        className="h-3.5 w-3.5 rounded border-zinc-600 bg-[#0F1114] accent-white"
                      />
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-2.5">
                        <Folder className="h-4 w-4 shrink-0 text-zinc-400" />
                        <div>
                          <div className="font-medium text-white">{proj.name}</div>
                          <div className="text-[11px] text-zinc-500">
                            {proj.corridor} &middot; {proj.dprVersion}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-3">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium ${statusBadgeClasses(
                          proj.status,
                        )}`}
                      >
                        {proj.status}
                      </span>
                    </td>
                    <td className="px-3 py-3">
                      <div className="w-24 space-y-1">
                        <div className="text-[11px] font-medium text-zinc-200">
                          {proj.progress}%
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#22252A]">
                          <div
                            className="h-full rounded-full bg-zinc-300"
                            style={{ width: `${proj.progress}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-3 text-zinc-300 tabular-nums">
                      {proj.documentsUploaded} / {proj.documentsExpected}
                    </td>
                    <td className="px-3 py-3">
                      <span className="rounded border border-[#22252A] bg-[#0F1114] px-2 py-0.5 text-[11px] text-zinc-300">
                        {proj.extraction}
                      </span>
                    </td>
                    <td className="px-3 py-3">
                      <span className="rounded border border-[#22252A] bg-[#0F1114] px-2 py-0.5 text-[11px] text-zinc-300">
                        {proj.validation}
                      </span>
                    </td>
                    <td className="px-3 py-3 text-zinc-300 tabular-nums">
                      {proj.findingsConfirmed !== null
                        ? `${proj.findingsConfirmed} / ${proj.findingsUnverified}`
                        : '—'}
                    </td>
                    <td className="px-3 py-3 text-zinc-400">{proj.lastUpdated}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="relative inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => onOpenProject('overview')}
                          className="inline-flex items-center gap-1 rounded-md border border-[#22252A] bg-[#0F1114] px-2.5 py-1 text-[11px] font-medium text-zinc-200 hover:border-zinc-600 cursor-pointer"
                        >
                          <ExternalLink className="h-3 w-3" />
                          Open
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            setOpenMenuId(openMenuId === proj.id ? null : proj.id)
                          }
                          className="rounded-md p-1 text-zinc-400 hover:bg-[#22252A] hover:text-white cursor-pointer"
                          aria-label={`More actions for ${proj.name}`}
                        >
                          <MoreHorizontal className="h-4 w-4" />
                        </button>

                        {openMenuId === proj.id && (
                          <div className="absolute right-0 top-8 z-20 w-40 rounded-lg border border-[#22252A] bg-[#14161A] py-1 text-left shadow-lg">
                            <button
                              type="button"
                              onClick={() => {
                                setOpenMenuId(null);
                                onOpenProject('overview');
                              }}
                              className="block w-full px-3 py-1.5 text-xs text-zinc-200 hover:bg-[#1E2229]"
                            >
                              Open Workspace
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setOpenMenuId(null);
                                setProjects((prev) =>
                                  prev.map((p) =>
                                    p.id === proj.id
                                      ? { ...p, status: 'Archived' }
                                      : p,
                                  ),
                                );
                              }}
                              className="block w-full px-3 py-1.5 text-xs text-zinc-400 hover:bg-[#1E2229]"
                            >
                              Archive (Demo)
                            </button>
                          </div>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#22252A] px-5 py-3 text-xs text-zinc-400">
          <div>
            Showing {startIdx}&ndash;{endIdx} of {filtered.length} projects
          </div>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="flex h-7 w-7 items-center justify-center rounded border border-[#22252A] bg-[#0F1114] text-zinc-300 disabled:opacity-40 cursor-pointer"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            {Array.from({ length: totalPages }, (_, i) => i + 1).map((num) => (
              <button
                key={num}
                type="button"
                onClick={() => setPage(num)}
                className={`h-7 min-w-7 rounded border px-2 text-xs font-medium cursor-pointer ${
                  num === safePage
                    ? 'border-zinc-500 bg-[#22252A] text-white'
                    : 'border-[#22252A] bg-[#0F1114] text-zinc-400 hover:text-white'
                }`}
              >
                {num}
              </button>
            ))}
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="flex h-7 w-7 items-center justify-center rounded border border-[#22252A] bg-[#0F1114] text-zinc-300 disabled:opacity-40 cursor-pointer"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </section>

      {/* Create Project Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-xl border border-[#22252A] bg-[#14161A] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">
                Create Project (Demo)
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="text-zinc-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleCreateProject} className="space-y-3 text-xs">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Project Name *
                  </label>
                  <input
                    type="text"
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    placeholder="e.g. NH-753B DPR"
                    className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Project ID *
                  </label>
                  <input
                    type="text"
                    value={formId}
                    onChange={(e) => setFormId(e.target.value)}
                    placeholder="e.g. NH-753B"
                    className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Highway / NH Number
                  </label>
                  <input
                    type="text"
                    value={formHighway}
                    onChange={(e) => setFormHighway(e.target.value)}
                    placeholder="e.g. NH-753B"
                    className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Corridor / Stretch
                  </label>
                  <input
                    type="text"
                    value={formCorridor}
                    onChange={(e) => setFormCorridor(e.target.value)}
                    placeholder="e.g. GJ/MH Border – Netrang"
                    className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    State
                  </label>
                  <input
                    type="text"
                    value={formState}
                    onChange={(e) => setFormState(e.target.value)}
                    placeholder="e.g. Gujarat / Maharashtra"
                    className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Project Length
                  </label>
                  <input
                    type="text"
                    value={formLength}
                    onChange={(e) => setFormLength(e.target.value)}
                    placeholder="e.g. 56.23 km"
                    className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  DPR Version
                </label>
                <input
                  type="text"
                  value={formVersion}
                  onChange={(e) => setFormVersion(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-zinc-200"
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  Project Description
                </label>
                <textarea
                  rows={2}
                  value={formDescription}
                  onChange={(e) => setFormDescription(e.target.value)}
                  placeholder="Brief scope of DPR package..."
                  className="w-full resize-none rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 py-2 text-zinc-200"
                />
              </div>

              {formError && <p className="text-rose-400">{formError}</p>}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="rounded-lg border border-[#22252A] bg-[#0F1114] px-3.5 py-1.5 font-medium text-zinc-300 hover:border-zinc-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-[#E4F222] px-4 py-1.5 font-semibold text-black hover:opacity-90"
                >
                  Create Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
