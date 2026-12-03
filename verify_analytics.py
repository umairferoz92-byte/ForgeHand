import asyncio
import os
import sqlite3
import sys

# Add src to path
sys.path.append(os.path.abspath("/home/coder/forgehand/forgehand-growth/src"))

# Mock dependencies
class MockDatabase:
    def __init__(self, db_path):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    def transaction(self): return self.conn
    def fetchall(self, query, params=()): return self.conn.execute(query, params).fetchall()
    def fetchone(self, query, params=()): return self.conn.execute(query, params).fetchone()

class MockAuditChain:
    def log(self, **kwargs): print(f"Audit log: {kwargs}")

from forgehand_growth.analytics import AnalyticsManager, AnalyticsConfig, AnalyticsPlatform

async def verify():
    db = MockDatabase("/home/coder/forgehand/forgehand-growth/growth.db")
    audit = MockAuditChain()
    manager = AnalyticsManager(db, audit)

    platforms = [
        AnalyticsPlatform.GOOGLE_ANALYTICS_4,
        AnalyticsPlatform.POSTHOG,
        AnalyticsPlatform.MIXPANEL,
        AnalyticsPlatform.AMPLITUDE,
        AnalyticsPlatform.HEAP,
        AnalyticsPlatform.PLAUSIBLE,
        AnalyticsPlatform.CUSTOM
    ]

    results = {}
    for p in platforms:
        config = AnalyticsConfig(
            platform=p,
            api_key="test_key",
            project_id="test_project",
            extra_config={"webhook_url": "https://example.com/webhook"} if p == AnalyticsPlatform.CUSTOM else {}
        )
        try:
            provider = manager.add_provider(config)
            results[p] = provider.is_configured()
        except Exception as e:
            results[p] = False
            print(f"Failed to add {p}: {e}")

    print(f"Configuration results: {results}")

if __name__ == "__main__":
    asyncio.run(verify())
