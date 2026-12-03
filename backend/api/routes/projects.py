"""Persistent Project Registry API routes."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Iterator, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.config import Settings, get_settings

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])

ProjectStatus = Literal["Active", "Completed", "Archived"]


class ProjectRecord(BaseModel):
    project_id: str
    project_name: str
    dpr_identifier: str
    description: str = ""
    status: ProjectStatus = "Active"
    dataset_ref: str = ""
    created_at_utc: str
    updated_at_utc: str


class ProjectsListResponse(BaseModel):
    projects: list[ProjectRecord]
    active_project_id: str | None = None


class CreateProjectRequest(BaseModel):
    project_id: str | None = Field(default=None, max_length=64)
    project_name: str = Field(..., min_length=1, max_length=200)
    dpr_identifier: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    dataset_ref: str = Field(default="", max_length=500)


class UpdateProjectRequest(BaseModel):
    project_name: str | None = Field(default=None, min_length=1, max_length=200)
    dpr_identifier: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    status: ProjectStatus | None = None
    dataset_ref: str | None = Field(default=None, max_length=500)


def _db_path(settings: Settings) -> Path:
    base = settings.resolved_processed_data_dir
    base.mkdir(parents=True, exist_ok=True)
    return base / "vistaar_projects.db"


@contextmanager
def _projects_db(settings: Settings) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(_db_path(settings))
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                project_name TEXT NOT NULL,
                dpr_identifier TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Active',
                dataset_ref TEXT NOT NULL DEFAULT '',
                created_at_utc TEXT NOT NULL,
                updated_at_utc TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS project_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                active_project_id TEXT
            )
            """
        )
        conn.commit()
        yield conn
    finally:
        conn.close()


def _row_to_project(row: sqlite3.Row) -> ProjectRecord:
    return ProjectRecord(**dict(row))


@router.get("", response_model=ProjectsListResponse)
def list_projects(settings: Settings = Depends(get_settings)) -> ProjectsListResponse:
    with _projects_db(settings) as conn:
        rows = conn.execute(
            "SELECT * FROM projects ORDER BY updated_at_utc DESC"
        ).fetchall()
        state = conn.execute("SELECT active_project_id FROM project_state WHERE id = 1").fetchone()
    return ProjectsListResponse(
        projects=[_row_to_project(r) for r in rows],
        active_project_id=state["active_project_id"] if state else None,
    )


@router.post("", response_model=ProjectRecord, status_code=201)
def create_project(
    body: CreateProjectRequest,
    settings: Settings = Depends(get_settings),
) -> ProjectRecord:
    pid = (body.project_id or f"proj-{uuid4().hex[:8]}").strip()
    now = datetime.now(timezone.utc).isoformat()
    with _projects_db(settings) as conn:
        existing = conn.execute("SELECT 1 FROM projects WHERE project_id = ?", (pid,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Project '{pid}' already exists.")
        conn.execute(
            """
            INSERT INTO projects (
                project_id, project_name, dpr_identifier, description, status, dataset_ref, created_at_utc, updated_at_utc
            ) VALUES (?, ?, ?, ?, 'Active', ?, ?, ?)
            """,
            (pid, body.project_name.strip(), body.dpr_identifier.strip(), body.description.strip(), body.dataset_ref.strip(), now, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (pid,)).fetchone()
    return _row_to_project(row)


@router.get("/{project_id}", response_model=ProjectRecord)
def get_project(project_id: str, settings: Settings = Depends(get_settings)) -> ProjectRecord:
    with _projects_db(settings) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return _row_to_project(row)


@router.patch("/{project_id}", response_model=ProjectRecord)
def update_project(
    project_id: str,
    body: UpdateProjectRequest,
    settings: Settings = Depends(get_settings),
) -> ProjectRecord:
    now = datetime.now(timezone.utc).isoformat()
    with _projects_db(settings) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
        current = dict(row)
        conn.execute(
            """
            UPDATE projects
            SET project_name = ?, dpr_identifier = ?, description = ?, status = ?, dataset_ref = ?, updated_at_utc = ?
            WHERE project_id = ?
            """,
            (
                body.project_name.strip() if body.project_name is not None else current["project_name"],
                body.dpr_identifier.strip() if body.dpr_identifier is not None else current["dpr_identifier"],
                body.description.strip() if body.description is not None else current["description"],
                body.status if body.status is not None else current["status"],
                body.dataset_ref.strip() if body.dataset_ref is not None else current["dataset_ref"],
                now,
                project_id,
            ),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    return _row_to_project(updated)


@router.post("/{project_id}/select", response_model=ProjectsListResponse)
def select_project(project_id: str, settings: Settings = Depends(get_settings)) -> ProjectsListResponse:
    with _projects_db(settings) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
        if row["status"] == "Archived":
            raise HTTPException(status_code=409, detail=f"Project '{project_id}' is archived.")
        conn.execute(
            "INSERT INTO project_state (id, active_project_id) VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET active_project_id = excluded.active_project_id",
            (project_id,),
        )
        conn.commit()
    return list_projects(settings)


@router.post("/{project_id}/archive", response_model=ProjectRecord)
def archive_project(project_id: str, settings: Settings = Depends(get_settings)) -> ProjectRecord:
    return update_project(project_id, UpdateProjectRequest(status="Archived"), settings)


def resolve_project_processed_dir(settings: Settings, project_id: str | None) -> Path:
    """Resolve the processed data directory for a specific project, or default when None."""
    if not project_id:
        return settings.resolved_processed_data_dir
    with _projects_db(settings) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    proj_dir = settings.resolved_processed_data_dir / "projects" / project_id
    proj_dir.mkdir(parents=True, exist_ok=True)
    return proj_dir


def resolve_project_datasets_dir(settings: Settings, project_id: str | None) -> Path:
    """Resolve the datasets directory for a specific project, or default when None."""
    if not project_id:
        return settings.resolved_datasets_dir
    with _projects_db(settings) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    dataset_ref = (row["dataset_ref"] or "").strip()
    if dataset_ref:
        candidate = Path(dataset_ref)
        if candidate.is_dir():
            return candidate
    ds_dir = settings.resolved_processed_data_dir / "projects" / project_id / "datasets"
    ds_dir.mkdir(parents=True, exist_ok=True)
    return ds_dir


def get_project_scoped_settings(
    project_id: str | None = None,
    settings: Settings = Depends(get_settings),
) -> Settings:
    """Return Settings scoped to project_id when provided, or default Settings when None."""
    if not project_id:
        return settings
    return settings.model_copy(
        update={
            "datasets_dir": resolve_project_datasets_dir(settings, project_id),
            "processed_data_dir": resolve_project_processed_dir(settings, project_id),
        }
    )
