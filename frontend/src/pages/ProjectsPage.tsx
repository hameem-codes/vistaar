import { useCallback, useEffect, useMemo, useState } from 'react';
import { Folder, Plus, Search, ExternalLink, Archive, CheckCircle2, RefreshCw, X } from 'lucide-react';
import {
  archiveProject,
  createProject,
  fetchProjects,
  selectProject,
  type ProjectRecord,
  type RegistryProjectStatus,
} from '../api/vistaar';
import type { NavTabId } from '../components/Sidebar';

interface ProjectsPageProps {
  onOpenProject: (tab: NavTabId) => void;
  onProjectSelected?: () => void;
}

type StatusTab = 'All' | RegistryProjectStatus;

function statusBadgeClasses(status: RegistryProjectStatus) {
  if (status === 'Active') {
    return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
  }
  if (status === 'Completed') {
    return 'bg-[#1E2026] text-zinc-200 border-[#2D3039]';
  }
  return 'bg-[#181A1F] text-zinc-400 border-[#282B33]';
}

export function ProjectsPage({ onOpenProject, onProjectSelected }: ProjectsPageProps) {
  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusTab, setStatusTab] = useState<StatusTab>('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [banner, setBanner] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [formName, setFormName] = useState('');
  const [formDpr, setFormDpr] = useState('');
  const [formDesc, setFormDesc] = useState('');
  const [formDatasetRef, setFormDatasetRef] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadProjects = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchProjects();
      setProjects(res.projects);
      setActiveProjectId(res.active_project_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load projects');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProjects();
  }, [loadProjects]);

  const filtered = useMemo(() => {
    return projects.filter((p) => {
      if (statusTab !== 'All' && p.status !== statusTab) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        return (
          p.project_name.toLowerCase().includes(q) ||
          p.dpr_identifier.toLowerCase().includes(q) ||
          p.project_id.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [projects, statusTab, searchQuery]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formName.trim() || !formDpr.trim()) return;
    setSubmitting(true);
    try {
      const created = await createProject({
        project_name: formName.trim(),
        dpr_identifier: formDpr.trim(),
        description: formDesc.trim(),
        dataset_ref: formDatasetRef.trim(),
      });
      setModalOpen(false);
      setFormName('');
      setFormDpr('');
      setFormDesc('');
      setFormDatasetRef('');
      setBanner(`Created project ${created.project_name} (${created.project_id}).`);
      await loadProjects();
    } catch (err) {
      setBanner(err instanceof Error ? err.message : 'Failed to create project');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSelect = async (projectId: string) => {
    try {
      await selectProject(projectId);
      setBanner(`Active project set to ${projectId}.`);
      onProjectSelected?.();
    } catch (err) {
      setBanner(err instanceof Error ? err.message : 'Failed to select project');
    }
  };

  const handleArchive = async (projectId: string) => {
    try {
      await archiveProject(projectId);
      setBanner(`Archived project ${projectId}.`);
      await loadProjects();
    } catch (err) {
      setBanner(err instanceof Error ? err.message : 'Failed to archive project');
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">Projects</h1>
          <p className="text-xs text-zinc-400">
            Persistent DPR project registry. Select an active project or create a new project record.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadProjects()}
            className="inline-flex items-center gap-1.5 rounded border border-white/[0.08] bg-[#16181D] px-3 py-1.5 text-xs text-zinc-300 hover:text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded bg-[#E4F222] px-3 py-1.5 text-xs font-medium text-black hover:bg-[#d5e31d]"
          >
            <Plus className="h-3.5 w-3.5" />
            New Project
          </button>
        </div>
      </div>

      {banner && (
        <div className="flex items-center justify-between rounded border border-[#E4F222]/30 bg-[#E4F222]/10 px-3 py-2 text-xs text-[#E4F222]">
          <span>{banner}</span>
          <button type="button" onClick={() => setBanner(null)} className="text-zinc-300 hover:text-white">
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-white/[0.06] bg-[#14161B] p-3">
        <div className="flex items-center gap-1.5">
          {(['All', 'Active', 'Completed', 'Archived'] as StatusTab[]).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setStatusTab(tab)}
              className={`rounded px-2.5 py-1 text-xs ${
                statusTab === tab
                  ? 'bg-[#E4F222] font-medium text-black'
                  : 'text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-200'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
        <div className="relative w-64">
          <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-zinc-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search projects..."
            className="w-full rounded border border-white/[0.08] bg-[#0B0C0E] py-1.5 pl-8 pr-3 text-xs text-zinc-200 placeholder:text-zinc-500"
          />
        </div>
      </div>

      {loading ? (
        <div className="rounded-lg border border-white/[0.06] bg-[#14161B] p-8 text-center text-xs text-zinc-400">
          Loading projects from backend...
        </div>
      ) : error ? (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-6 text-center space-y-2">
          <div className="text-xs text-red-300">{error}</div>
          <button
            type="button"
            onClick={() => void loadProjects()}
            className="rounded border border-red-400/40 px-3 py-1 text-xs text-red-200 hover:bg-red-500/20"
          >
            Retry
          </button>
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-lg border border-white/[0.06] bg-[#14161B] p-8 text-center text-xs text-zinc-400">
          No projects found. Click "New Project" to register a DPR project.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((proj) => {
            const isActive = proj.project_id === activeProjectId;
            return (
              <div
                key={proj.project_id}
                className={`rounded-lg border p-4 space-y-3 bg-[#14161B] ${
                  isActive ? 'border-[#E4F222]/50' : 'border-white/[0.06]'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <Folder className="h-4 w-4 shrink-0 text-[#E4F222]" />
                    <div className="min-w-0">
                      <div className="truncate text-sm font-medium text-white">{proj.project_name}</div>
                      <div className="truncate text-[11px] font-mono text-zinc-400">
                        {proj.dpr_identifier} · {proj.project_id}
                      </div>
                    </div>
                  </div>
                  <span className={`shrink-0 rounded border px-2 py-0.5 text-[10px] ${statusBadgeClasses(proj.status)}`}>
                    {proj.status}
                  </span>
                </div>

                {proj.description && (
                  <p className="text-xs text-zinc-400 line-clamp-2">{proj.description}</p>
                )}

                <div className="flex items-center justify-between pt-2 border-t border-white/[0.06] text-[11px]">
                  <div className="flex items-center gap-2">
                    {proj.status !== 'Archived' && (
                      <button
                        type="button"
                        onClick={() => void handleSelect(proj.project_id)}
                        className={`inline-flex items-center gap-1 rounded px-2 py-1 ${
                          isActive
                            ? 'bg-[#E4F222]/15 text-[#E4F222]'
                            : 'bg-white/[0.05] text-zinc-300 hover:bg-white/[0.1]'
                        }`}
                      >
                        <CheckCircle2 className="h-3 w-3" />
                        {isActive ? 'Active' : 'Select'}
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => onOpenProject('overview')}
                      className="inline-flex items-center gap-1 rounded bg-white/[0.05] px-2 py-1 text-zinc-300 hover:bg-white/[0.1]"
                    >
                      <ExternalLink className="h-3 w-3" />
                      Open
                    </button>
                  </div>
                  {proj.status !== 'Archived' && (
                    <button
                      type="button"
                      onClick={() => void handleArchive(proj.project_id)}
                      className="inline-flex items-center gap-1 text-zinc-400 hover:text-zinc-200"
                    >
                      <Archive className="h-3 w-3" />
                      Archive
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <form
            onSubmit={handleCreate}
            className="w-full max-w-md rounded-lg border border-white/[0.1] bg-[#14161B] p-5 space-y-3"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white">Create Project</h2>
              <button type="button" onClick={() => setModalOpen(false)} className="text-zinc-400 hover:text-white">
                <X className="h-4 w-4" />
              </button>
            </div>
            <input
              required
              value={formName}
              onChange={(e) => setFormName(e.target.value)}
              placeholder="Project name (e.g. NH-753B 4-Laning)"
              className="w-full rounded border border-white/[0.08] bg-[#0B0C0E] px-3 py-1.5 text-xs text-white"
            />
            <input
              required
              value={formDpr}
              onChange={(e) => setFormDpr(e.target.value)}
              placeholder="DPR identifier (e.g. NH-753B)"
              className="w-full rounded border border-white/[0.08] bg-[#0B0C0E] px-3 py-1.5 text-xs text-white"
            />
            <input
              value={formDatasetRef}
              onChange={(e) => setFormDatasetRef(e.target.value)}
              placeholder="Dataset / storage reference (optional)"
              className="w-full rounded border border-white/[0.08] bg-[#0B0C0E] px-3 py-1.5 text-xs text-white"
            />
            <textarea
              rows={2}
              value={formDesc}
              onChange={(e) => setFormDesc(e.target.value)}
              placeholder="Description (optional)"
              className="w-full rounded border border-white/[0.08] bg-[#0B0C0E] px-3 py-1.5 text-xs text-white"
            />
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="rounded border border-white/[0.08] px-3 py-1.5 text-xs text-zinc-300"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="rounded bg-[#E4F222] px-3 py-1.5 text-xs font-medium text-black disabled:opacity-50"
              >
                {submitting ? 'Creating...' : 'Create'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
