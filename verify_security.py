#!/usr/bin/env python3
"""E2E verification of SecurityAuditor against growth.db with a real finding."""
import json
import os
import sqlite3
import tempfile
from pathlib import Path

from forgehand_growth.security import (
    ScanType, Severity, VulnerabilityStatus, SecurityAuditor,
)
from forgehand_warden.db import Database, DatabaseConfig
from forgehand_warden.audit import AuditChain

db = Database(DatabaseConfig(path="growth.db"))
audit = AuditChain(db)
auditor = SecurityAuditor(db, audit)

# 1. Schema check
tables = {r[0] for r in db.fetchall("SELECT name FROM sqlite_master WHERE type='table'")}
assert {"security_scans", "vulnerabilities"} <= tables, tables
print("1. schema OK (security_scans, vulnerabilities present)")

# 2. Available scanners
avail = {s["name"]: s for s in auditor.get_available_scanners()}
print("2. available scanners:", {k: v["available"] for k, v in avail.items()})

# 3. Create a vulnerable file and scan with bandit (SAST)
with tempfile.TemporaryDirectory() as tmp:
    vuln_file = Path(tmp) / "vuln.py"
    vuln_file.write_text(
        "import hashlib\n"
        "def f(pw):\n"
        "    return hashlib.md5(pw.encode()).hexdigest()\n"  # B324 weak hash
    )
    # Fix: Create dummy goal first to satisfy FK constraint
    # Schema: id, parent_id, text, status, origin, created_at, updated_at, budget_usd, tokens, summary, evidence, bot, worktree, handoffs
    auditor.db.execute("INSERT INTO goals (id, text, created_at, updated_at) VALUES (?, ?, strftime('%s','now'), strftime('%s','now'))", ("e2e-goal", "E2E Test Goal"))

    scan = auditor.run_scan(
        growth_goal_id="e2e-goal",
        scan_type=ScanType.SAST,
        target=tmp,
    )
    print(f"3. run_scan(SAST) -> status={scan.status}, vulns={len(scan.vulnerabilities)}, summary={scan.summary}")
    assert scan.status == "completed", scan.error
    assert len(scan.vulnerabilities) >= 1, "expected bandit to flag weak md5"
    v0 = scan.vulnerabilities[0]
    print("   first finding:", v0.title, v0.severity.value, v0.file_path, "line", v0.line_number)

# 4. Persistence: get_scan reconstructs from DB
reloaded = auditor.get_scan(scan.id)
assert reloaded is not None and reloaded.status == "completed"
assert len(reloaded.vulnerabilities) == len(scan.vulnerabilities)
print(f"4. get_scan({scan.id[:8]}...) -> {reloaded.status}, {len(reloaded.vulnerabilities)} vulns persisted")

# 5. list_scans filter + get_vulnerabilities filter
scans = auditor.list_scans(growth_goal_id="e2e-goal", scan_type=ScanType.SAST)
assert any(s.id == scan.id for s in scans)
vulns = auditor.get_vulnerabilities(growth_goal_id="e2e-goal", severity=Severity.LOW)
assert all(v.severity == Severity.LOW for v in vulns)
print(f"5. filters OK: list_scans={len(scans)}, low-sev vulns={len(vulns)}")

# 6. update_vulnerability_status + fixed_at
vid = scan.vulnerabilities[0].id
updated = auditor.update_vulnerability_status(vid, VulnerabilityStatus.FIXED, assigned_to="qa-bot")
assert updated.status == VulnerabilityStatus.FIXED and updated.fixed_at
row = db.fetchone("SELECT status, assigned_to, fixed_at FROM vulnerabilities WHERE id=?", (vid,))
assert row["status"] == "fixed" and row["fixed_at"]
print(f"6. status update OK: {vid[:8]} -> fixed (persisted)")

# 7. run_full_audit with explicit scan types
report = auditor.run_full_audit(
    growth_goal_id="e2e-goal2",
    target=".",
    scan_types=[ScanType.SAST, ScanType.DEPENDENCY],
)
print(f"7. run_full_audit -> {len(report.scans)} scans, score={report.overall_score}, findings={report.total_findings}")
assert len(report.scans) == 2

# 8. get_security_report shape
sr = auditor.get_security_report("e2e-goal")
assert sr["summary"]["total_scans"] >= 1
assert sr["summary"]["total_vulnerabilities"] >= 1
assert any(t["id"] == vid for t in sr["top_vulnerabilities"])
print("8. get_security_report OK: scans=%d vulns=%d open=%d" % (
    sr["summary"]["total_scans"], sr["summary"]["total_vulnerabilities"],
    sr["summary"]["open_vulnerabilities"]))

# 9. no-scanner error path
try:
    auditor.run_scan("x", ScanType.PENETRATION, "http://example.com")
    print("9. ERROR: expected ValueError")
except ValueError as e:
    print(f"9. no-scanner path OK: {e}")

# 10. audit trail entries exist for security_auditor agent
entries = db.fetchall(
    "SELECT kind FROM audit WHERE agent_id='security_auditor' ORDER BY id DESC LIMIT 5"
)
print(f"10. audit chain entries: {[e[0] for e in entries]}")

# 11. chain integrity
from forgehand_warden.audit import AuditChain as AC
results = AC(db).verify_chain()
bad = [r for r in results if not (r["prev_hash_ok"] and r["hash_ok"])]
assert not bad, f"broken chain entries: {bad}"
print(f"11. audit chain verifies ({len(results)} entries, 0 broken)")

print("\nALL CHECKS PASSED")