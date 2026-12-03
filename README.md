# Forgehand Growth Engine

Build → Test → Grow. Forgehand Growth Engine manages social media accounts, campaigns,
analytics, security audits, and niche-specific growth strategies for Forgehand projects.

## Installation

```bash
pip install -e .
```

Optional platform integrations:

```bash
pip install "forgehand-growth[all]"
```

## Quick Start

```python
from forgehand_growth import GrowthEngine, NicheType, GrowthGoal
from forgehand_warden.db import Database, DatabaseConfig

db = Database(DatabaseConfig(path="forgehand.db"))
engine = GrowthEngine(db)

# Niche-specific growth strategies
strategy = engine.niche.get_strategy_by_niche(NicheType.SAAS)
print(strategy.name, len(strategy.phases), "phases")

# Full growth lifecycle goal
goal = GrowthGoal(
    niche=NicheType.SAAS.value,
    name="SaaS Launch",
    target_platforms=["linkedin", "twitter"],
    budget_usd=5000,
)
plan = engine.generate_execution_plan(goal, strategy)
print(len(plan.tactics), "tactics,", len(plan.milestones), "milestones")
```

## Modules

| Module | Purpose |
|--------|---------|
| `growth_engine` | `GrowthEngine` orchestrates the build → test → grow lifecycle plus `GrowthGoal` |
| `niche_strategies` | `NicheStrategyEngine` with 16 built-in niche growth strategies |
| `campaigns` | `CampaignManager`, `Campaign`, `CampaignType`, `CampaignStatus` |
| `social_accounts` | `SocialAccountManager`, connected social platforms |
| `analytics` | `AnalyticsManager` with GA4, PostHog, Mixpanel, Amplitude, Plausible providers |
| `security` | `SecurityAuditor`, vulnerability scans and reports |
| `developer` | `DeveloperAgent`, project scaffolding, code generation |

## Extras

- `forgehand-growth[meta]` — Meta/Facebook & Instagram APIs
- `forgehand-growth[twitter]` — Tweepy / Twitter API v2
- `forgehand-growth[linkedin]` — LinkedIn API
- `forgehand-growth[analytics]` — Google Analytics Data, PostHog
- `forgehand-growth[all]` — everything above

## License

Private — Forgehand.