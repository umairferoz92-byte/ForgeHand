# DeveloperAgent Subsystem — Ownership Summary

**Owned by:** the DeveloperAgent subagent (this session).  
**Location:** `src/forgehand_growth/developer.py`  
**Exposed as:** `GrowthEngine.developer` (lazy property, `src/forgehand_growth/growth_engine.py`)  
**Runtime:** venv at `.venv`; DB `growth.db` (sqlite, forgehand-warden schema); tables `dev_projects` / `dev_tasks` created idempotently via `CREATE TABLE IF NOT EXISTS`.

## What it owns

Project and task lifecycle for the build half of forgehand-growth:
- **Projects:** create, get, list (filter by growth goal), scaffold from template, status tracking (`initializing` → `active`).
- **Tasks:** create, get, list (filter by project and/or status), status transitions (`pending` → `in_progress` → `completed`/`failed`/`blocked`) with auto `started_at`/`completed_at` timestamps.
- **Supporting:** template engine (12 project-type × stack templates), code generator stub (React/Vue/FastAPI), test/lint/build command detection and execution.
- **Audit:** every project creation, task update, and code generation is appended to the warden `audit` chain (agent_id `developer_agent`). Note: `audit.goal_id` is a FK into `goals`, so a growth goal must exist before calling project/task creation — `GrowthEngine.create_growth_goal` handles this.

## Public API

Enums: `ProjectType` (8 values), `TechStack` (35 values across frontend/backend/mobile/desktop/db/infra), `TaskStatus` (5: pending, in_progress, completed, failed, blocked).  
Dataclasses: `Project`, `DevTask`, `CodeFile`.

`DeveloperAgent(db: Database, audit_chain: AuditChain)`
- `create_project(growth_goal_id, name, description, project_type, tech_stack, root_path="") -> Project`
- `scaffold_project(project_id) -> bool`
- `get_project(project_id) -> Project | None`
- `list_projects(growth_goal_id=None) -> list[Project]`
- `create_task(project_id, title, description, task_type, priority=0, assignee="", dependencies=None) -> DevTask`
- `update_task_status(task_id, status, files_changed=None) -> DevTask` (raises ValueError if missing)
- `get_task(task_id) -> DevTask | None`
- `list_tasks(project_id=None, status=None) -> list[DevTask]`
- `generate_code(project_id, spec) -> str` (raises ValueError if missing)
- `run_tests(project_id) / run_lint(project_id) / build_project(project_id) -> dict`

## Verification (against ./growth.db, venv python)

Verified end-to-end: 11 projects created across all 8 project types and representative stacks (react, nextjs, fastapi, go, flutter, react_native, astro, multi-stack nextjs+postgresql+docker, etc.), each round-tripped through `get_project` and a raw `SELECT` of `dev_projects`. 5 tasks created, one per status, each transitioned via `update_task_status` and re-read to confirm persistence. `list_tasks` project/status filters and `list_projects` goal filter all correct. `scaffold_project` wrote `package.json` + `src/App.jsx` to disk and flipped project status to `active`. Result: **passed, zero errors**. Verification scratch: `/home/coder/.hermes/cache/scratch/verify_developer.py`.
