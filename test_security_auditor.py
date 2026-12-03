#!/usr/bin/env python3
from forgehand_growth import GrowthEngine
from forgehand_warden.db import Database, DatabaseConfig

db = Database(DatabaseConfig(path="growth.db"))
engine = GrowthEngine(db=db)

goal = engine.create_growth_goal(
    name="Test Security Goal",
    description="Test goal for security auditor verification",
    niche="general",
    target_platforms=["web"],
    tech_stack={"frontend": "react", "backend": "python", "db": "sqlite"},
    kpis={"revenue": 1000.0, "users": 1000.0},
    budget_usd=50.0,
)
print(f"Created goal: {goal.name} (ID: {goal.id})")

print("Available scanners:", engine.security.get_available_scanners())

report = engine.security.run_full_audit(goal.id, target=".")
print("Scans:", [(s.scan_type.value, s.status, s.scanner) for s in report.scans])
print("Overall score:", report.overall_score)
print("Total findings:", report.total_findings)

scans = engine.security.list_scans(growth_goal_id=goal.id)
print("Persisted scans:", len(scans))
for scan in scans:
    print("  ", scan.scan_type.value, scan.status, scan.scanner, scan.summary)

vulns = engine.security.get_vulnerabilities(growth_goal_id=goal.id)
print("Vulns found:", len(vulns))
for v in vulns[:5]:
    print("  ", v.title, v.severity.value, v.scan_type.value, v.file_path)

print("Security report summary:", engine.security.get_security_report(goal.id)["summary"])
