#!/usr/bin/env python3
"""Security audit script for CI/CD pipeline."""
import sys
import sqlite3
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from forgehand_growth import GrowthEngine
from forgehand_warden.db import Database, DatabaseConfig


def main():
    """Run security audit for CI."""
    # Create test DB from schema
    schema_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'SQLITE_SCHEMA.sql')
    test_db = 'test.db'

    conn = sqlite3.connect(test_db)
    with open(schema_path) as f:
        conn.executescript(f.read())
    conn.close()

    db = Database(DatabaseConfig(path=test_db))
    engine = GrowthEngine(db=db)

    goal = engine.create_growth_goal(
        name='CI Security Test',
        description='Test goal for security audit',
        niche='general',
        target_platforms=['web'],
        tech_stack={'frontend': 'react', 'backend': 'python', 'db': 'sqlite'},
        kpis={'revenue': 1000.0, 'users': 1000.0},
        budget_usd=50.0,
    )

    report = engine.security.run_full_audit(goal.id, target='.')
    print(f'Security audit: {len(report.scans)} scans, {report.total_findings} findings, score={report.overall_score}')

    # Fail if critical findings
    critical = sum(1 for s in report.scans for v in s.vulnerabilities if v.severity.value == 'critical')
    if critical > 0:
        print(f'FAIL: {critical} critical findings')
        sys.exit(1)

    print('PASS: No critical findings')
    sys.exit(0)


if __name__ == '__main__':
    main()