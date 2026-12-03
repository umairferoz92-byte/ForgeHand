#!/usr/bin/env python3
"""
Growth Engine - Central orchestrator for Build → Test → Grow lifecycle.
Coordinates social accounts, campaigns, niche strategies, analytics, and security.
"""

import uuid
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
from contextlib import contextmanager

from forgehand_warden.db import Database, get_database
from forgehand_warden.audit import AuditChain
from forgehand_warden.policy import PolicyEngine, PolicyContext, PolicyDecision
from forgehand_agent.goal_engine import GoalEngine, Goal, GoalStatus
from .developer import DeveloperAgent, Project, ProjectType, TechStack, DevTask, TaskStatus


class GrowthStatus(str, Enum):
    """Growth goal lifecycle states."""
    PLANNING = "planning"
    BUILDING = "building"
    TESTING = "testing"
    SECURING = "securing"
    DEPLOYING = "deploying"
    GROWING = "growing"
    OPTIMIZING = "optimizing"
    MAINTAINING = "maintaining"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class GrowthGoal:
    """Represents a full lifecycle goal: build app/site → secure → grow."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    niche: str = "general"  # saas, ecommerce, mobile-app, content, fintech, health, edtech
    status: GrowthStatus = GrowthStatus.PLANNING
    target_platforms: List[str] = field(default_factory=list)  # web, ios, android, desktop
    tech_stack: Dict[str, str] = field(default_factory=dict)  # frontend, backend, db, infra
    
    # Social & Growth
    social_accounts: List[str] = field(default_factory=list)  # account IDs
    active_campaigns: List[str] = field(default_factory=list)  # campaign IDs
    niche_strategy_id: Optional[str] = None
    
    # Metrics
    kpis: Dict[str, float] = field(default_factory=dict)  # target KPIs
    current_metrics: Dict[str, float] = field(default_factory=dict)
    
    # Security
    security_score: float = 0.0
    vulnerabilities: List[Dict] = field(default_factory=list)
    
    # Meta
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    budget_usd: float = 0.0
    spent_usd: float = 0.0
    
    # Parent goal linking (to forgehand-agent goals)
    parent_goal_id: Optional[str] = None


class GrowthEngine:
    """
    Central orchestrator for the full Build → Test → Grow lifecycle.
    
    Phases:
    1. PLANNING - Define niche, tech stack, target platforms, KPIs
    2. BUILDING - Coordinate with forgehand-agent to build app/website
    3. TESTING - Run tests, QA, load testing
    4. SECURING - Security audit, penetration testing, compliance
    5. DEPLOYING - Deploy to staging/production
    6. GROWING - Launch campaigns, social media, SEO, ASO
    7. OPTIMIZING - A/B testing, conversion optimization, retention
    8. MAINTAINING - Ongoing monitoring, updates, community management
    """
    
    VALID_TRANSITIONS = {
        GrowthStatus.PLANNING: [GrowthStatus.BUILDING, GrowthStatus.FAILED],
        GrowthStatus.BUILDING: [GrowthStatus.TESTING, GrowthStatus.PLANNING, GrowthStatus.FAILED],
        GrowthStatus.TESTING: [GrowthStatus.SECURING, GrowthStatus.BUILDING, GrowthStatus.FAILED],
        GrowthStatus.SECURING: [GrowthStatus.DEPLOYING, GrowthStatus.TESTING, GrowthStatus.FAILED],
        GrowthStatus.DEPLOYING: [GrowthStatus.GROWING, GrowthStatus.SECURING, GrowthStatus.FAILED],
        GrowthStatus.GROWING: [GrowthStatus.OPTIMIZING, GrowthStatus.MAINTAINING, GrowthStatus.PAUSED, GrowthStatus.FAILED],
        GrowthStatus.OPTIMIZING: [GrowthStatus.GROWING, GrowthStatus.MAINTAINING, GrowthStatus.PAUSED],
        GrowthStatus.MAINTAINING: [GrowthStatus.GROWING, GrowthStatus.OPTIMIZING, GrowthStatus.PAUSED, GrowthStatus.COMPLETED],
        GrowthStatus.PAUSED: [GrowthStatus.GROWING, GrowthStatus.MAINTAINING, GrowthStatus.COMPLETED],
        GrowthStatus.COMPLETED: [],
        GrowthStatus.FAILED: [GrowthStatus.PLANNING],
    }
    
    def __init__(
        self,
        db: Optional[Database] = None,
        policy_engine: Optional[PolicyEngine] = None,
        audit_chain: Optional[AuditChain] = None,
        goal_engine: Optional[GoalEngine] = None,
    ):
        self.db = db or get_database()
        self.policy = policy_engine or PolicyEngine(self.db)
        self.audit = audit_chain or AuditChain(self.db)
        self.goal_engine = goal_engine or GoalEngine(self.db, self.policy, None, self.audit)
        
        # Sub-systems (lazy initialized)
        self._social_manager = None
        self._campaign_manager = None
        self._niche_engine = None
        self._analytics = None
        self._security_auditor = None
        self._developer_agent = None
        
        self._hooks: Dict[str, List[Callable]] = {}
        
        # Ensure growth tables exist
        self._init_schema()
    
    def _init_schema(self):
        """Initialize growth-specific database tables."""
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS growth_goals (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    niche TEXT NOT NULL DEFAULT 'general',
                    status TEXT NOT NULL DEFAULT 'planning',
                    target_platforms TEXT NOT NULL DEFAULT '[]',
                    tech_stack TEXT NOT NULL DEFAULT '{}',
                    social_accounts TEXT NOT NULL DEFAULT '[]',
                    active_campaigns TEXT NOT NULL DEFAULT '[]',
                    niche_strategy_id TEXT,
                    kpis TEXT NOT NULL DEFAULT '{}',
                    current_metrics TEXT NOT NULL DEFAULT '{}',
                    security_score REAL NOT NULL DEFAULT 0.0,
                    vulnerabilities TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    completed_at REAL,
                    budget_usd REAL NOT NULL DEFAULT 0.0,
                    spent_usd REAL NOT NULL DEFAULT 0.0,
                    parent_goal_id TEXT
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_growth_goals_status ON growth_goals(status)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_growth_goals_niche ON growth_goals(niche)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_growth_goals_parent ON growth_goals(parent_goal_id)
            """)
            
            # Social accounts table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS social_accounts (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT REFERENCES growth_goals(id),
                    platform TEXT NOT NULL,
                    account_id TEXT NOT NULL,
                    username TEXT,
                    display_name TEXT,
                    credentials_encrypted TEXT NOT NULL,
                    permissions TEXT NOT NULL DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'active',
                    follower_count INTEGER DEFAULT 0,
                    following_count INTEGER DEFAULT 0,
                    engagement_rate REAL DEFAULT 0.0,
                    last_sync_at REAL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_social_accounts_goal ON social_accounts(growth_goal_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_social_accounts_platform ON social_accounts(platform)
            """)
            
            # Campaigns table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT REFERENCES growth_goals(id),
                    name TEXT NOT NULL,
                    campaign_type TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'draft',
                    objective TEXT,
                    targeting TEXT NOT NULL DEFAULT '{}',
                    creative_assets TEXT NOT NULL DEFAULT '[]',
                    budget_usd REAL NOT NULL DEFAULT 0.0,
                    spent_usd REAL NOT NULL DEFAULT 0.0,
                    bid_strategy TEXT NOT NULL DEFAULT 'auto',
                    start_date REAL,
                    end_date REAL,
                    schedule TEXT NOT NULL DEFAULT '{}',
                    metrics TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_campaigns_goal ON campaigns(growth_goal_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_campaigns_status ON campaigns(status)
            """)
            
            # Niche strategies table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS niche_strategies (
                    id TEXT PRIMARY KEY,
                    niche_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    phases TEXT NOT NULL DEFAULT '[]',
                    recommended_stack TEXT NOT NULL DEFAULT '{}',
                    key_metrics TEXT NOT NULL DEFAULT '[]',
                    common_pitfalls TEXT NOT NULL DEFAULT '[]',
                    benchmarks TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            
            # Analytics snapshots table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_snapshots (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT REFERENCES growth_goals(id),
                    platform TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    timestamp REAL NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}'
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analytics_goal ON analytics_snapshots(growth_goal_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analytics_platform ON analytics_snapshots(platform)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analytics_timestamp ON analytics_snapshots(timestamp)
            """)
            
            # Security audit results table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS security_audits (
                    id TEXT PRIMARY KEY,
                    growth_goal_id TEXT REFERENCES growth_goals(id),
                    audit_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    score REAL NOT NULL DEFAULT 0.0,
                    findings TEXT NOT NULL DEFAULT '[]',
                    recommendations TEXT NOT NULL DEFAULT '[]',
                    raw_report TEXT,
                    started_at REAL NOT NULL,
                    completed_at REAL,
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_security_audits_goal ON security_audits(growth_goal_id)
            """)
    
    # ========================================================================
    # Growth Goal Management
    # ========================================================================
    
    def create_growth_goal(
        self,
        name: str,
        description: str = "",
        niche: str = "general",
        target_platforms: List[str] = None,
        tech_stack: Dict[str, str] = None,
        kpis: Dict[str, float] = None,
        budget_usd: float = 0.0,
        parent_goal_id: Optional[str] = None,
    ) -> GrowthGoal:
        """Create a new growth goal (full lifecycle)."""
        goal = GrowthGoal(
            name=name,
            description=description,
            niche=niche,
            target_platforms=target_platforms or ["web"],
            tech_stack=tech_stack or {},
            kpis=kpis or {},
            budget_usd=budget_usd,
            parent_goal_id=parent_goal_id,
        )
        
        import json
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO growth_goals (
                    id, name, description, niche, status, target_platforms, tech_stack,
                    social_accounts, active_campaigns, kpis, current_metrics,
                    created_at, updated_at, budget_usd, spent_usd, parent_goal_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                goal.id, goal.name, goal.description, goal.niche, goal.status.value,
                json.dumps(goal.target_platforms), json.dumps(goal.tech_stack),
                json.dumps(goal.social_accounts), json.dumps(goal.active_campaigns),
                json.dumps(goal.kpis), json.dumps(goal.current_metrics),
                goal.created_at, goal.updated_at, goal.budget_usd, goal.spent_usd,
                goal.parent_goal_id,
            ))
            # Also insert into goals table for audit FK - map growth status to valid goals status
            status_map = {
                "planning": "waiting", "building": "running", "testing": "running",
                "securing": "running", "deploying": "running", "growing": "running",
                "optimizing": "running", "maintaining": "running", "paused": "blocked",
                "completed": "done", "failed": "failed",
            }
            conn.execute("""
                INSERT INTO goals (id, text, status, origin, created_at, updated_at, budget_usd, tokens, bot)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                goal.id, f"Growth: {goal.name}", status_map.get(goal.status.value, "waiting"), "growth_engine",
                goal.created_at, goal.updated_at, goal.budget_usd, 0, "growth-engine"
            ))
        
        self._fire_hook("created", goal)
        self._audit("growth_goal_created", {"goal_id": goal.id, "name": goal.name, "niche": goal.niche}, goal.id)
        return goal
    
    def get_growth_goal(self, goal_id: str) -> Optional[GrowthGoal]:
        """Get a growth goal by ID."""
        import json
        row = self.db.fetchone("SELECT * FROM growth_goals WHERE id = ?", (goal_id,))
        if not row:
            return None
        return self._row_to_goal(row)
    
    def list_growth_goals(self, status: Optional[GrowthStatus] = None, niche: Optional[str] = None) -> List[GrowthGoal]:
        """List growth goals with optional filters."""
        import json
        query = "SELECT * FROM growth_goals WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status.value)
        if niche:
            query += " AND niche = ?"
            params.append(niche)
        query += " ORDER BY created_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_goal(row) for row in rows]
    
    def transition(self, goal_id: str, new_status: GrowthStatus, **kwargs) -> bool:
        """Transition growth goal to new status with validation."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")
        
        valid = self.VALID_TRANSITIONS.get(goal.status, [])
        if new_status not in valid:
            raise ValueError(f"Invalid transition: {goal.status} → {new_status}")
        
        old_status = goal.status
        goal.status = new_status
        goal.updated_at = time.time()
        
        # Handle phase-specific logic
        if new_status == GrowthStatus.COMPLETED:
            goal.completed_at = time.time()
        
        import json
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE growth_goals SET status = ?, updated_at = ?, completed_at = ? WHERE id = ?
            """, (goal.status.value, goal.updated_at, goal.completed_at, goal.id))
        
        self._fire_hook("transition", goal, old_status=old_status, new_status=new_status)
        self._audit("growth_goal_transition", {
            "goal_id": goal.id, "old_status": old_status.value, "new_status": new_status.value
        }, goal.id)
        return True
    
    def update_metrics(self, goal_id: str, metrics: Dict[str, float]) -> GrowthGoal:
        """Update current metrics for a growth goal."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")
        
        goal.current_metrics.update(metrics)
        goal.updated_at = time.time()
        
        import json
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE growth_goals SET current_metrics = ?, updated_at = ? WHERE id = ?
            """, (json.dumps(goal.current_metrics), goal.updated_at, goal.id))
        
        # Store as analytics snapshots
        analytics = self.analytics
        for metric_name, value in metrics.items():
            analytics.record_metric(goal_id, "custom", metric_name, value, {"source": "manual_update"})
        
        self._fire_hook("metrics_updated", goal, metrics=metrics)
        return goal
    
    def _row_to_goal(self, row) -> GrowthGoal:
        import json
        return GrowthGoal(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            niche=row["niche"],
            status=GrowthStatus(row["status"]),
            target_platforms=json.loads(row["target_platforms"]),
            tech_stack=json.loads(row["tech_stack"]),
            social_accounts=json.loads(row["social_accounts"]),
            active_campaigns=json.loads(row["active_campaigns"]),
            niche_strategy_id=row["niche_strategy_id"],
            kpis=json.loads(row["kpis"]),
            current_metrics=json.loads(row["current_metrics"]),
            security_score=row["security_score"],
            vulnerabilities=json.loads(row["vulnerabilities"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            completed_at=row["completed_at"],
            budget_usd=row["budget_usd"],
            spent_usd=row["spent_usd"],
            parent_goal_id=row["parent_goal_id"],
        )
    
    # ========================================================================
    # Sub-system Access (Lazy Initialization)
    # ========================================================================
    
    @property
    def social(self) -> "SocialAccountManager":
        if self._social_manager is None:
            from .social_accounts import SocialAccountManager
            self._social_manager = SocialAccountManager(self.db, self.audit)
        return self._social_manager
    
    @property
    def campaigns(self) -> "CampaignManager":
        if self._campaign_manager is None:
            from .campaigns import CampaignManager
            self._campaign_manager = CampaignManager(self.db, self.audit, self.social)
        return self._campaign_manager
    
    @property
    def niche(self) -> "NicheStrategyEngine":
        if self._niche_engine is None:
            from .niche_strategies import NicheStrategyEngine
            self._niche_engine = NicheStrategyEngine(self.db)
        return self._niche_engine
    
    @property
    def analytics(self) -> "AnalyticsManager":
        if self._analytics is None:
            from .analytics import AnalyticsManager
            self._analytics = AnalyticsManager(self.db, self.audit)
        return self._analytics
    
    @property
    def security(self) -> "SecurityAuditor":
        if self._security_auditor is None:
            from .security import SecurityAuditor
            self._security_auditor = SecurityAuditor(self.db, self.audit)
        return self._security_auditor

    @property
    def developer(self) -> DeveloperAgent:
        if self._developer_agent is None:
            self._developer_agent = DeveloperAgent(self.db, self.audit)
        return self._developer_agent
    
    # ========================================================================
    # High-Level Workflow Methods
    # ========================================================================
    
    def execute_build_phase(self, goal_id: str, build_spec: Dict) -> bool:
            """Execute the BUILDING phase - use DeveloperAgent to build app/site."""
            goal = self.get_growth_goal(goal_id)
            if not goal:
                raise ValueError(f"Growth goal {goal_id} not found")

            # Create development project
            project_type = ProjectType.FULLSTACK
            if "mobile" in goal.target_platforms:
                project_type = ProjectType.MOBILE_APP
            elif "web" in goal.target_platforms:
                project_type = ProjectType.WEB_APP
            elif "desktop" in goal.target_platforms:
                project_type = ProjectType.DESKTOP_APP

            tech_stack = [TechStack(s) for s in goal.tech_stack.values() if s]
        
            project = self.developer.create_project(
                growth_goal_id=goal_id,
                name=goal.name,
                description=goal.description,
                project_type=project_type,
                tech_stack=tech_stack,
            )

            # Scaffold the project
            self.developer.scaffold_project(project.id)

            # Create initial tasks based on build_spec
            for task_spec in build_spec.get("tasks", []):
                self.developer.create_task(
                    project_id=project.id,
                    title=task_spec.get("title", "Task"),
                    description=task_spec.get("description", ""),
                    task_type=task_spec.get("type", "feature"),
                    priority=task_spec.get("priority", 0),
                )

            self.transition(goal_id, GrowthStatus.BUILDING)
            return True
    
    def execute_test_phase(self, goal_id: str, test_suite: Dict) -> bool:
        """Execute the TESTING phase - run tests, QA, load testing."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")
        
        # Create test sub-goals
        test_goal = self.goal_engine.create_goal(
            text=f"Run test suite: {test_suite.get('name', 'full regression')}",
            origin="growth_engine",
            parent_id=goal.parent_goal_id,
            budget_usd=test_suite.get("budget", 50.0),
            bot="forgehand-tester",
        )
        
        self.transition(goal_id, GrowthStatus.TESTING)
        return True
    
    def execute_security_phase(self, goal_id: str, audit_types: List[str] = None) -> "VulnerabilityReport":
        """Execute the SECURING phase - security audit, pen testing, compliance."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")
        
        self.transition(goal_id, GrowthStatus.SECURING)
        
        # Run security audit
        report = self.security.run_full_audit(goal_id, audit_types or ["sast", "dast", "deps", "config"])
        
        # Update goal with security score
        goal.security_score = report.overall_score
        # Aggregate findings from all scans
        all_findings = []
        for scan in report.scans:
            all_findings.extend(scan.vulnerabilities)
        goal.vulnerabilities = [f.__dict__ for f in all_findings]
        goal.updated_at = time.time()
        
        import json
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE growth_goals SET security_score = ?, vulnerabilities = ?, updated_at = ? WHERE id = ?
            """, (goal.security_score, json.dumps(goal.vulnerabilities), goal.updated_at, goal.id))
        
        return report
    
    def execute_growth_phase(self, goal_id: str, strategy_id: Optional[str] = None) -> "StrategyPlan":
        """Execute the GROWING phase - launch campaigns, social media, SEO/ASO."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")

        # Get or create niche strategy
        if strategy_id:
            strategy = self.niche.get_strategy(strategy_id)
        else:
            strategy = self.niche.get_or_create_strategy(goal.niche)

        goal.niche_strategy_id = strategy.id
        # Follow valid transitions: SECURING → DEPLOYING → GROWING
        if goal.status == GrowthStatus.SECURING:
            self.transition(goal_id, GrowthStatus.DEPLOYING)
        self.transition(goal_id, GrowthStatus.GROWING)

        # Generate and execute campaign plan
        plan = self.niche.generate_execution_plan(goal, strategy)
        
        # Create campaigns for each tactic
        for tactic in plan.tactics:
            campaign = self.campaigns.create_campaign(
                growth_goal_id=goal_id,
                name=f"{goal.name} - {tactic.name}",
                campaign_type=tactic.campaign_type,
                platform=tactic.platform,
                objective=tactic.objective,
                targeting=tactic.targeting,
                budget_usd=tactic.budget_usd,
                start_date=None,
                end_date=None,
            )
            goal.active_campaigns.append(campaign.id)
        
        # Link social accounts
        from forgehand_growth.social_accounts import SocialPlatform
        for platform_str in goal.target_platforms:
            try:
                platform = SocialPlatform(platform_str)
            except ValueError:
                continue  # Skip non-social platforms like 'web', 'ios', etc.
            accounts = self.social.list_accounts(growth_goal_id=goal_id, platform=platform)
            if accounts:
                goal.social_accounts.extend([a.id for a in accounts])
        
        import json
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE growth_goals SET niche_strategy_id = ?, social_accounts = ?, 
                    active_campaigns = ?, updated_at = ? WHERE id = ?
            """, (goal.niche_strategy_id, json.dumps(goal.social_accounts), 
                  json.dumps(goal.active_campaigns), goal.updated_at, goal.id))
        
        return plan
    
    def execute_optimize_phase(self, goal_id: str) -> Dict:
        """Execute the OPTIMIZING phase - A/B testing, conversion optimization."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")
        
        self.transition(goal_id, GrowthStatus.OPTIMIZING)
        
        # Analyze current metrics vs KPIs
        gaps = {}
        for kpi, target in goal.kpis.items():
            current = goal.current_metrics.get(kpi, 0)
            if current < target:
                gaps[kpi] = {"target": target, "current": current, "gap": target - current}
        
        # Generate optimization recommendations
        recommendations = self.analytics.generate_optimizations(goal_id, gaps)
        
        return {"gaps": gaps, "recommendations": recommendations}
    
    def get_dashboard_data(self, goal_id: str) -> Dict:
        """Get comprehensive dashboard data for a growth goal."""
        goal = self.get_growth_goal(goal_id)
        if not goal:
            raise ValueError(f"Growth goal {goal_id} not found")
        
        # Aggregate data from all sub-systems
        return {
            "goal": {
                "id": goal.id,
                "name": goal.name,
                "niche": goal.niche,
                "status": goal.status.value,
                "progress": self._calculate_progress(goal),
                "budget_used_pct": (goal.spent_usd / goal.budget_usd * 100) if goal.budget_usd > 0 else 0,
            },
            "security": {
                "score": goal.security_score,
                "vulnerabilities_count": len(goal.vulnerabilities),
                "critical_vulns": len([v for v in goal.vulnerabilities if v.get("severity") == "critical"]),
            },
            "social": {
                "accounts_count": len(goal.social_accounts),
                "total_followers": sum(
                    self.social.get_account(aid).follower_count 
                    for aid in goal.social_accounts 
                    if self.social.get_account(aid)
                ),
            },
            "campaigns": {
                "active": len(goal.active_campaigns),
                "total_spent": sum(
                    self.campaigns.get_campaign(cid).spent_usd 
                    for cid in goal.active_campaigns 
                    if self.campaigns.get_campaign(cid)
                ),
            },
            "metrics": {
                "kpis": goal.kpis,
                "current": goal.current_metrics,
                "kpi_achievement": {
                    k: (goal.current_metrics.get(k, 0) / v * 100) if v > 0 else 0
                    for k, v in goal.kpis.items()
                },
            },
        }
    
    def _calculate_progress(self, goal: GrowthGoal) -> float:
        """Calculate overall progress percentage based on phase."""
        phase_weights = {
            GrowthStatus.PLANNING: 5,
            GrowthStatus.BUILDING: 20,
            GrowthStatus.TESTING: 35,
            GrowthStatus.SECURING: 45,
            GrowthStatus.DEPLOYING: 55,
            GrowthStatus.GROWING: 70,
            GrowthStatus.OPTIMIZING: 85,
            GrowthStatus.MAINTAINING: 95,
            GrowthStatus.COMPLETED: 100,
            GrowthStatus.PAUSED: 50,
            GrowthStatus.FAILED: 0,
        }
        base = phase_weights.get(goal.status, 0)
        
        # Add metric-based progress within phase
        if goal.kpis:
            achieved = sum(1 for k, v in goal.kpis.items() if goal.current_metrics.get(k, 0) >= v)
            total = len(goal.kpis)
            metric_bonus = (achieved / total) * 5 if total > 0 else 0
            return min(100, base + metric_bonus)
        
        return base
    
    # ========================================================================
    # Hooks & Audit
    # ========================================================================
    
    def register_hook(self, event: str, callback: Callable) -> None:
        if event not in self._hooks:
            self._hooks[event] = []
        self._hooks[event].append(callback)
    
    def _fire_hook(self, event: str, goal: GrowthGoal, **kwargs) -> None:
        for callback in self._hooks.get(event, []):
            try:
                callback(goal, **kwargs)
            except Exception:
                pass
    
    def _audit(self, kind: str, detail: Dict, goal_id: str) -> None:
        self.audit.append(
            kind=kind,
            agent_id="growth_engine",
            detail=detail,
            goal_id=goal_id,
        )