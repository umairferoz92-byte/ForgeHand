#!/usr/bin/env python3
"""
Developer Agent - AI-powered application and website development.
Helps create, modify, and maintain codebases with best practices.
"""

import json
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from forgehand_warden.db import Database
from forgehand_warden.audit import AuditChain


class ProjectType(str, Enum):
    WEB_APP = "web_app"
    MOBILE_APP = "mobile_app"
    API_SERVICE = "api_service"
    CLI_TOOL = "cli_tool"
    LIBRARY = "library"
    DESKTOP_APP = "desktop_app"
    STATIC_SITE = "static_site"
    FULLSTACK = "fullstack"


class TechStack(str, Enum):
    # Frontend
    REACT = "react"
    VUE = "vue"
    SVELTE = "svelte"
    NEXTJS = "nextjs"
    NUXT = "nuxt"
    REMIX = "remix"
    ASTRO = "astro"
    HTMX = "htmx"
    
    # Backend
    FASTAPI = "fastapi"
    DJANGO = "django"
    FLASK = "flask"
    EXPRESS = "express"
    NESTJS = "nestjs"
    GO = "go"
    RUST_AXUM = "rust_axum"
    NODE = "node"
    
    # Mobile
    REACT_NATIVE = "react_native"
    FLUTTER = "flutter"
    SWIFT = "swift"
    KOTLIN = "kotlin"
    
    # Desktop
    ELECTRON = "electron"
    TAURI = "tauri"
    QT = "qt"
    
    # Database
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"
    REDIS = "redis"
    SQLITE = "sqlite"
    SUPABASE = "supabase"
    FIREBASE = "firebase"
    
    # Infrastructure
    DOCKER = "docker"
    KUBERNETES = "kubernetes"
    TERRAFORM = "terraform"
    VERCEL = "vercel"
    NETLIFY = "netlify"
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass
class DevTask:
    """Development task."""
    id: str
    project_id: str
    title: str
    description: str
    task_type: str  # feature, bugfix, refactor, test, docs, setup
    status: TaskStatus = TaskStatus.PENDING
    priority: int = 0
    assignee: str = ""
    dependencies: List[str] = field(default_factory=list)
    files_changed: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


@dataclass
class Project:
    """Development project."""
    id: str
    growth_goal_id: str
    name: str
    description: str
    project_type: ProjectType
    tech_stack: List[TechStack] = field(default_factory=list)
    root_path: str = ""
    repository_url: str = ""
    branch: str = "main"
    status: str = "initializing"  # initializing, active, completed, archived
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class CodeFile:
    """Code file representation."""
    path: str
    content: str
    language: str
    size: int
    lines: int
    last_modified: float


class TemplateEngine:
    """Project template engine."""
    
    TEMPLATES = {
        (ProjectType.WEB_APP, TechStack.REACT): "react-vite",
        (ProjectType.WEB_APP, TechStack.NEXTJS): "nextjs",
        (ProjectType.WEB_APP, TechStack.VUE): "vue-vite",
        (ProjectType.WEB_APP, TechStack.SVELTE): "svelte-vite",
        (ProjectType.API_SERVICE, TechStack.FASTAPI): "fastapi",
        (ProjectType.API_SERVICE, TechStack.EXPRESS): "express",
        (ProjectType.API_SERVICE, TechStack.NESTJS): "nestjs",
        (ProjectType.API_SERVICE, TechStack.GO): "go-gin",
        (ProjectType.MOBILE_APP, TechStack.REACT_NATIVE): "react-native-expo",
        (ProjectType.MOBILE_APP, TechStack.FLUTTER): "flutter",
        (ProjectType.STATIC_SITE, TechStack.ASTRO): "astro",
        (ProjectType.STATIC_SITE, TechStack.NEXTJS): "nextjs-static",
    }
    
    @classmethod
    def get_template(cls, project_type: ProjectType, primary_stack: TechStack) -> Optional[str]:
        return cls.TEMPLATES.get((project_type, primary_stack))
    
    @classmethod
    def create_from_template(cls, template: str, target_dir: Path, variables: Dict[str, str]) -> bool:
        """Create project from template (simplified - would use cookiecutter in reality)."""
        # This is a placeholder - real implementation would use cookiecutter or similar
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            
            # Create basic structure based on template
            if "react" in template:
                cls._create_react_vite(target_dir, variables)
            elif "nextjs" in template:
                cls._create_nextjs(target_dir, variables)
            elif "fastapi" in template:
                cls._create_fastapi(target_dir, variables)
            elif "express" in template:
                cls._create_express(target_dir, variables)
            elif "flutter" in template:
                cls._create_flutter(target_dir, variables)
            else:
                cls._create_generic(target_dir, variables)
            
            return True
        except Exception:
            return False
    
    @classmethod
    def _create_react_vite(cls, target_dir: Path, variables: Dict[str, str]):
        # package.json
        pkg = {
            "name": variables.get("project_name", "my-app"),
            "version": "0.1.0",
            "private": True,
            "type": "module",
            "scripts": {
                "dev": "vite",
                "build": "vite build",
                "preview": "vite preview",
                "lint": "eslint . --ext js,jsx",
            },
            "dependencies": {
                "react": "^18.2.0",
                "react-dom": "^18.2.0",
            },
            "devDependencies": {
                "@vitejs/plugin-react": "^4.2.0",
                "vite": "^5.0.0",
                "eslint": "^8.55.0",
            },
        }
        (target_dir / "package.json").write_text(json.dumps(pkg, indent=2))
        
        # vite.config.js
        (target_dir / "vite.config.js").write_text("""import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: { port: 3000 }
})""")
        
        # index.html
        (target_dir / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{variables.get("project_name", "My App")}</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>""")
        
        # src directory
        src = target_dir / "src"
        src.mkdir()
        
        (src / "main.jsx").write_text("""import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)""")
        
        (src / "App.jsx").write_text(f"""function App() {{
  return (
    <div style={{ padding: '2rem', fontFamily: 'system-ui' }}>
      <h1>{variables.get("project_name", "My App")}</h1>
      <p>Welcome to your new React app!</p>
    </div>
  )
}}

export default App""")
        
        (src / "index.css").write_text("""* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; }""")
    
    @classmethod
    def _create_nextjs(cls, target_dir: Path, variables: Dict[str, str]):
        pkg = {
            "name": variables.get("project_name", "my-app"),
            "version": "0.1.0",
            "private": True,
            "scripts": {
                "dev": "next dev",
                "build": "next build",
                "start": "next start",
                "lint": "next lint",
            },
            "dependencies": {
                "next": "14.0.0",
                "react": "^18.2.0",
                "react-dom": "^18.2.0",
            },
            "devDependencies": {
                "eslint": "^8.55.0",
                "eslint-config-next": "14.0.0",
            },
        }
        (target_dir / "package.json").write_text(json.dumps(pkg, indent=2))
        
        app_dir = target_dir / "app"
        app_dir.mkdir(parents=True)
        
        (app_dir / "page.tsx").write_text(f"""export default function Home() {{
  return (
    <main style={{ padding: '2rem', fontFamily: 'system-ui' }}>
      <h1>{variables.get("project_name", "My App")}</h1>
      <p>Welcome to your new Next.js app!</p>
    </main>
  )
}}""")
        
        (app_dir / "layout.tsx").write_text("""export const metadata = { title: 'My App' }
export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}""")
    
    @classmethod
    def _create_fastapi(cls, target_dir: Path, variables: Dict[str, str]):
        (target_dir / "requirements.txt").write_text("""fastapi==0.109.0
uvicorn==0.27.0
pydantic==2.5.0
python-dotenv==1.0.0""")
        
        (target_dir / "main.py").write_text(f"""from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="{variables.get("project_name", "My API")}")

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    quantity: int = 1

@app.get("/")
async def root():
    return {{"message": "Welcome to {variables.get("project_name", "My API")}"}}

@app.get("/health")
async def health():
    return {{"status": "healthy"}}

@app.post("/items/")
async def create_item(item: Item):
    return {{"item": item, "total": item.price * item.quantity}}""")
        
        (target_dir / ".env.example").write_text("""# Environment variables
DATABASE_URL=sqlite:///./app.db
SECRET_KEY=your-secret-key-here""")
    
    @classmethod
    def _create_express(cls, target_dir: Path, variables: Dict[str, str]):
        pkg = {
            "name": variables.get("project_name", "my-api"),
            "version": "1.0.0",
            "main": "index.js",
            "type": "module",
            "scripts": {
                "start": "node index.js",
                "dev": "node --watch index.js",
            },
            "dependencies": {
                "express": "^4.18.0",
                "cors": "^2.8.5",
                "dotenv": "^16.3.0",
            },
        }
        (target_dir / "package.json").write_text(json.dumps(pkg, indent=2))
        
        (target_dir / "index.js").write_text(f"""import express from 'express'
import cors from 'cors'
import 'dotenv/config'

const app = express()
const PORT = process.env.PORT || 3000

app.use(cors())
app.use(express.json())

app.get('/', (req, res) => {{
  res.json({{ message: 'Welcome to {variables.get("project_name", "My API")}' }})
}})

app.get('/health', (req, res) => {{
  res.json({{ status: 'healthy' }})
}})

app.listen(PORT, () => {{
  console.log(`Server running on port ${{PORT}}`)
}})""")
    
    @classmethod
    def _create_flutter(cls, target_dir: Path, variables: Dict[str, str]):
        # This would normally run `flutter create` but we'll create basic structure
        (target_dir / "pubspec.yaml").write_text(f"""name: {variables.get("project_name", "my_app").lower().replace(" ", "_")}
description: A new Flutter project.
version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter
  cupertino_icons: ^1.0.6

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^3.0.0

flutter:
  uses-material-design: true""")
        
        lib_dir = target_dir / "lib"
        lib_dir.mkdir()
        
        (lib_dir / "main.dart").write_text(f"""import 'package:flutter/material.dart';

void main() {{
  runApp(const MyApp());
}}

class MyApp extends StatelessWidget {{
  const MyApp({{super.key}});

  @override
  Widget build(BuildContext context) {{
    return MaterialApp(
      title: '{variables.get("project_name", "My App")}',
      theme: ThemeData(
        primarySwatch: Colors.blue,
        useMaterial3: true,
      ),
      home: const MyHomePage(),
    );
  }}
}}

class MyHomePage extends StatelessWidget {{
  const MyHomePage({{super.key}});

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(title: const Text('{variables.get("project_name", "My App")}')),
      body: const Center(
        child: Text('Welcome to your new Flutter app!'),
      ),
    );
  }}
}}""")
    
    @classmethod
    def _create_generic(cls, target_dir: Path, variables: Dict[str, str]):
        (target_dir / "README.md").write_text(f"""# {variables.get("project_name", "My Project")}

{variables.get("description", "A new project.")}

## Getting Started

```bash
# Add setup instructions here
```

## License

MIT""")


class CodeGenerator:
    """AI-assisted code generation (placeholder for LLM integration)."""
    
    def __init__(self, api_key: str = ""):
        self.api_key = api_key
    
    def generate_component(self, spec: Dict[str, Any]) -> str:
        """Generate a component from specification."""
        # Placeholder - would integrate with LLM
        component_type = spec.get("type", "component")
        name = spec.get("name", "Component")
        framework = spec.get("framework", "react")
        
        if framework == "react":
            return self._generate_react_component(name, spec)
        elif framework == "vue":
            return self._generate_vue_component(name, spec)
        elif framework == "fastapi":
            return self._generate_fastapi_endpoint(name, spec)
        return f"// Generated {component_type}: {name}"
    
    def _generate_react_component(self, name: str, spec: Dict) -> str:
        props = spec.get("props", [])
        prop_types = ", ".join([f"{p['name']}: {p.get('type', 'any')}" for p in props])
        prop_destructuring = ", ".join([p['name'] for p in props])
        
        return f"""import React from 'react'

interface {name}Props {{
  {chr(10).join([f"  {p['name']}: {p.get('type', 'any')}" for p in props])}
}}

export function {name}({{ {prop_destructuring} }}: {name}Props) {{
  return (
    <div className="{name.lower()}">
      <h2>{name}</h2>
      {{/* Component implementation */}}
    </div>
  )
}}"""
    
    def _generate_vue_component(self, name: str, spec: Dict) -> str:
        props = spec.get("props", [])
        return f"""<script setup lang="ts">
interface Props {{
  {chr(10).join([f"  {p['name']}: {p.get('type', 'any')}" for p in props])}
}}

defineProps<Props>()
</script>

<template>
  <div class="{name.lower()}">
    <h2>{name}</h2>
    <!-- Component implementation -->
  </div>
</template>

<style scoped>
/* Styles */
</style>"""
    
    def _generate_fastapi_endpoint(self, name: str, spec: Dict) -> str:
        return f"""from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

router = APIRouter()

class {name}Request(BaseModel):
    {chr(10).join([f"    {p['name']}: {p.get('type', 'str')}" for p in spec.get('params', [])])}

class {name}Response(BaseModel):
    success: bool
    data: dict

@router.post("/{name.lower()}", response_model={name}Response)
async def {name.lower()}(request: {name}Request):
    \"\"\"{spec.get('description', f'{name} endpoint')}\"\"\"
    # Implementation here
    return {name}Response(success=True, data={{}})
"""


class DeveloperAgent:
    """
    Developer agent that helps create and maintain applications.
    Integrates with project templates, code generation, and task management.
    """
    
    def __init__(self, db: Database, audit_chain: AuditChain):
        self.db = db
        self.audit = audit_chain
        self.template_engine = TemplateEngine()
        self.code_generator = CodeGenerator()
        self._init_schema()
    
    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dev_projects (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT,
                    name TEXT NOT NULL,
                    description TEXT,
                    project_type TEXT NOT NULL,
                    tech_stack TEXT NOT NULL DEFAULT '[]',
                    root_path TEXT,
                    repository_url TEXT,
                    branch TEXT DEFAULT 'main',
                    status TEXT NOT NULL DEFAULT 'initializing',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dev_tasks (
                    id TEXT PRIMARY KEY,
                    project_id TEXT REFERENCES dev_projects(id),
                    title TEXT NOT NULL,
                    description TEXT,
                    task_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    priority INTEGER DEFAULT 0,
                    assignee TEXT,
                    dependencies TEXT NOT NULL DEFAULT '[]',
                    files_changed TEXT NOT NULL DEFAULT '[]',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL,
                    started_at REAL,
                    completed_at REAL
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_dev_tasks_project ON dev_tasks(project_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_dev_tasks_status ON dev_tasks(status)
            """)
    
    def create_project(
        self,
        growth_goal_id: str,
        name: str,
        description: str,
        project_type: ProjectType,
        tech_stack: List[TechStack],
        root_path: str = "",
    ) -> Project:
        """Create a new development project."""
        project = Project(
            id=str(uuid.uuid4()),
            growth_goal_id=growth_goal_id,
            name=name,
            description=description,
            project_type=project_type,
            tech_stack=tech_stack,
            root_path=root_path or f"./projects/{name.lower().replace(' ', '-')}",
        )
        
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO dev_projects (
                    id, growth_goal_id, name, description, project_type,
                    tech_stack, root_path, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                project.id, project.growth_goal_id, project.name, project.description,
                project.project_type.value, json.dumps([t.value for t in project.tech_stack]),
                project.root_path, project.status, project.created_at, project.updated_at,
            ))
        
        self.audit.append(
            kind="project_created",
            agent_id="developer_agent",
            detail={"project_id": project.id, "name": name, "type": project_type.value},
            goal_id=growth_goal_id,
        )
        
        return project
    
    def scaffold_project(self, project_id: str) -> bool:
        """Scaffold project from template."""
        project = self.get_project(project_id)
        if not project:
            return False
        
        # Determine primary tech stack
        primary_stack = project.tech_stack[0] if project.tech_stack else None
        if not primary_stack:
            return False
        
        template = self.template_engine.get_template(project.project_type, primary_stack)
        if not template:
            return False
        
        target_dir = Path(project.root_path)
        variables = {
            "project_name": project.name,
            "description": project.description,
        }
        
        success = self.template_engine.create_from_template(template, target_dir, variables)
        
        if success:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE dev_projects SET status = ?, updated_at = ? WHERE id = ?",
                    ("active", time.time(), project_id),
                )
            
            self.audit.append(
                kind="project_scaffolded",
                agent_id="developer_agent",
                detail={"project_id": project_id, "template": template},
                goal_id=project.growth_goal_id,
            )
        
        return success
    
    def get_project(self, project_id: str) -> Optional[Project]:
        row = self.db.fetchone("SELECT * FROM dev_projects WHERE id = ?", (project_id,))
        if not row:
            return None
        return self._row_to_project(row)
    
    def list_projects(self, growth_goal_id: Optional[str] = None) -> List[Project]:
        query = "SELECT * FROM dev_projects WHERE 1=1"
        params = []
        if growth_goal_id:
            query += " AND growth_goal_id = ?"
            params.append(growth_goal_id)
        query += " ORDER BY created_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_project(row) for row in rows]
    
    def create_task(
        self,
        project_id: str,
        title: str,
        description: str,
        task_type: str,
        priority: int = 0,
        assignee: str = "",
        dependencies: List[str] = None,
    ) -> DevTask:
        """Create a development task."""
        task = DevTask(
            id=str(uuid.uuid4()),
            project_id=project_id,
            title=title,
            description=description,
            task_type=task_type,
            priority=priority,
            assignee=assignee,
            dependencies=dependencies or [],
        )
        
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO dev_tasks (
                    id, project_id, title, description, task_type, status,
                    priority, assignee, dependencies, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task.id, task.project_id, task.title, task.description,
                task.task_type, task.status.value, task.priority,
                task.assignee, json.dumps(task.dependencies), task.created_at,
            ))
        
        return task
    
    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        files_changed: List[str] = None,
    ) -> DevTask:
        """Update task status."""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        task.status = status
        if files_changed:
            task.files_changed = files_changed
        
        if status == TaskStatus.IN_PROGRESS and not task.started_at:
            task.started_at = time.time()
        elif status == TaskStatus.COMPLETED:
            task.completed_at = time.time()
        
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE dev_tasks SET
                    status = ?, files_changed = ?, started_at = ?, completed_at = ?
                WHERE id = ?
            """, (
                status.value, json.dumps(task.files_changed),
                task.started_at, task.completed_at, task_id,
            ))
        
        project = self.get_project(task.project_id)
        if project:
            self.audit.append(
                kind="task_updated",
                agent_id="developer_agent",
                detail={"task_id": task_id, "status": status.value},
                goal_id=project.growth_goal_id,
            )
        
        return task
    
    def get_task(self, task_id: str) -> Optional[DevTask]:
        row = self.db.fetchone("SELECT * FROM dev_tasks WHERE id = ?", (task_id,))
        if not row:
            return None
        return self._row_to_task(row)
    
    def list_tasks(
        self,
        project_id: Optional[str] = None,
        status: Optional[TaskStatus] = None,
    ) -> List[DevTask]:
        query = "SELECT * FROM dev_tasks WHERE 1=1"
        params = []
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        if status:
            query += " AND status = ?"
            params.append(status.value)
        query += " ORDER BY priority DESC, created_at ASC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_task(row) for row in rows]
    
    def generate_code(
        self,
        project_id: str,
        spec: Dict[str, Any],
    ) -> str:
        """Generate code from specification."""
        project = self.get_project(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        # Determine framework from tech stack
        framework = "react"
        for stack in project.tech_stack:
            if stack in [TechStack.REACT, TechStack.NEXTJS]:
                framework = "react"
                break
            elif stack in [TechStack.VUE, TechStack.NUXT]:
                framework = "vue"
                break
            elif stack in [TechStack.FASTAPI]:
                framework = "fastapi"
                break
        
        spec["framework"] = framework
        code = self.code_generator.generate_component(spec)
        
        self.audit.append(
            kind="code_generated",
            agent_id="developer_agent",
            detail={"project_id": project_id, "spec": spec},
            goal_id=project.growth_goal_id,
        )
        
        return code
    
    def run_tests(self, project_id: str) -> Dict[str, Any]:
        """Run project tests."""
        project = self.get_project(project_id)
        if not project:
            return {"success": False, "error": "Project not found"}
        
        target_dir = Path(project.root_path)
        if not target_dir.exists():
            return {"success": False, "error": "Project directory not found"}
        
        # Detect test command
        test_cmd = self._detect_test_command(target_dir, project.tech_stack)
        if not test_cmd:
            return {"success": False, "error": "No test command detected"}
        
        try:
            result = subprocess.run(
                test_cmd, cwd=target_dir, capture_output=True, text=True, timeout=300
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(test_cmd),
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Tests timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def run_lint(self, project_id: str) -> Dict[str, Any]:
        """Run project linter."""
        project = self.get_project(project_id)
        if not project:
            return {"success": False, "error": "Project not found"}
        
        target_dir = Path(project.root_path)
        if not target_dir.exists():
            return {"success": False, "error": "Project directory not found"}
        
        lint_cmd = self._detect_lint_command(target_dir, project.tech_stack)
        if not lint_cmd:
            return {"success": False, "error": "No lint command detected"}
        
        try:
            result = subprocess.run(
                lint_cmd, cwd=target_dir, capture_output=True, text=True, timeout=120
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(lint_cmd),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def build_project(self, project_id: str) -> Dict[str, Any]:
        """Build project for production."""
        project = self.get_project(project_id)
        if not project:
            return {"success": False, "error": "Project not found"}
        
        target_dir = Path(project.root_path)
        if not target_dir.exists():
            return {"success": False, "error": "Project directory not found"}
        
        build_cmd = self._detect_build_command(target_dir, project.tech_stack)
        if not build_cmd:
            return {"success": False, "error": "No build command detected"}
        
        try:
            result = subprocess.run(
                build_cmd, cwd=target_dir, capture_output=True, text=True, timeout=300
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(build_cmd),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _detect_test_command(self, target_dir: Path, tech_stack: List[TechStack]) -> Optional[List[str]]:
        pkg_json = target_dir / "package.json"
        if pkg_json.exists():
            try:
                pkg = json.loads(pkg_json.read_text())
                scripts = pkg.get("scripts", {})
                if "test" in scripts:
                    return ["npm", "test"]
                if "test:unit" in scripts:
                    return ["npm", "run", "test:unit"]
            except Exception:
                pass
        
        if TechStack.FASTAPI in tech_stack or TechStack.DJANGO in tech_stack:
            if (target_dir / "pytest.ini").exists() or (target_dir / "pyproject.toml").exists():
                return ["pytest"]
        
        if TechStack.GO in tech_stack:
            return ["go", "test", "./..."]
        
        if TechStack.RUST_AXUM in tech_stack:
            return ["cargo", "test"]
        
        if TechStack.FLUTTER in tech_stack:
            return ["flutter", "test"]
        
        return None
    
    def _detect_lint_command(self, target_dir: Path, tech_stack: List[TechStack]) -> Optional[List[str]]:
        pkg_json = target_dir / "package.json"
        if pkg_json.exists():
            try:
                pkg = json.loads(pkg_json.read_text())
                scripts = pkg.get("scripts", {})
                if "lint" in scripts:
                    return ["npm", "run", "lint"]
            except Exception:
                pass
        
        if TechStack.FASTAPI in tech_stack:
            if (target_dir / "pyproject.toml").exists():
                return ["ruff", "check", "."]
        
        if TechStack.GO in tech_stack:
            return ["golangci-lint", "run"]
        
        return None
    
    def _detect_build_command(self, target_dir: Path, tech_stack: List[TechStack]) -> Optional[List[str]]:
        pkg_json = target_dir / "package.json"
        if pkg_json.exists():
            try:
                pkg = json.loads(pkg_json.read_text())
                scripts = pkg.get("scripts", {})
                if "build" in scripts:
                    return ["npm", "run", "build"]
            except Exception:
                pass
        
        if TechStack.GO in tech_stack:
            return ["go", "build"]
        
        if TechStack.RUST_AXUM in tech_stack:
            return ["cargo", "build", "--release"]
        
        if TechStack.FLUTTER in tech_stack:
            return ["flutter", "build", "apk"]
        
        return None
    
    def _row_to_project(self, row) -> Project:
        return Project(
            id=row["id"],
            growth_goal_id=row["growth_goal_id"],
            name=row["name"],
            description=row["description"],
            project_type=ProjectType(row["project_type"]),
            tech_stack=[TechStack(t) for t in json.loads(row["tech_stack"])],
            root_path=row["root_path"],
            repository_url=row["repository_url"],
            branch=row["branch"],
            status=row["status"],
            metadata=json.loads(row["metadata"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
    
    def _row_to_task(self, row) -> DevTask:
        return DevTask(
            id=row["id"],
            project_id=row["project_id"],
            title=row["title"],
            description=row["description"],
            task_type=row["task_type"],
            status=TaskStatus(row["status"]),
            priority=row["priority"],
            assignee=row["assignee"],
            dependencies=json.loads(row["dependencies"]),
            files_changed=json.loads(row["files_changed"]),
            metadata=json.loads(row["metadata"]),
            created_at=row["created_at"],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
        )