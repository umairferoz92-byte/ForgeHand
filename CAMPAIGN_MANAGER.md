# Campaign Manager — CAMPAIGN-01

**Identity**: CAMPAIGN-01, the growth marketing agent specialized in turning budget into measurable growth across 15 campaign types and 14 platforms.

**Subsystem**: CampaignManager at `src/forgehand_growth/campaigns.py`

---

## Overview

The CampaignManager orchestrates the full campaign lifecycle: creation, status transitions, metrics tracking, performance recording, ROI calculation, optimization, and launch across all supported campaign types and platforms. It integrates with the `forgehand_warden` stack (Database with WAL mode, AuditChain with SHA256 hash chaining, and SocialAccountManager for platform posting).

All 15 campaign types and 14 platforms are verified working. All CRUD operations, status transitions, metrics, performance, ROI, optimization, and launch functionality pass comprehensive verification testing.

---

## Public API

### Enums

| Enum | Values |
|------|--------|
| `CampaignType` | `PAID_SOCIAL`, `ORGANIC_SOCIAL`, `INFLUENCER`, `EMAIL`, `PUSH`, `SMS`, `SEO`, `ASO`, `CONTENT`, `REFERRAL`, `COMMUNITY`, `PR`, `OUTREACH`, `PAID_SEARCH`, `PARTNERSHIP` (15 types) |
| `CampaignStatus` | `DRAFT`, `SCHEDULED`, `ACTIVE`, `PAUSED`, `COMPLETED`, `CANCELLED`, `ERROR`, `ARCHIVED` (8 statuses) |
| `SocialPlatform` | `FACEBOOK`, `INSTAGRAM`, `THREADS`, `TWITTER`, `X`, `LINKEDIN`, `TIKTOK`, `YOUTUBE`, `REDDIT`, `DISCORD`, `TELEGRAM`, `WHATSAPP_BUSINESS`, `SNAPCHAT`, `PINTEREST` (14 platforms) |

### `CAMPAIGN_OBJECTIVES` — Valid objectives per campaign type

| Campaign Type | Valid Objectives |
|--------------|-----------------|
| `PAID_SOCIAL` | brand_awareness, reach, traffic, engagement, app_installs, video_views, lead_generation, conversions, catalog_sales, store_traffic |
| `ORGANIC_SOCIAL` | engagement, community_growth, brand_awareness, traffic |
| `INFLUENCER` | brand_awareness, reach, engagement, conversions, ugc |
| `EMAIL` | engagement, conversions, retention, reactivation |
| `SEO` | organic_traffic, keyword_rankings, conversions |
| `ASO` | app_store_visits, installs, keyword_rankings, ratings |
| `CONTENT` | brand_awareness, traffic, lead_generation, engagement, education |
| `PUSH` | engagement, retention, reactivation, conversions |
| `SMS` | conversions, retention, reactivation, promotions |
| `REFERRAL` | user_acquisition, conversions, viral_growth |
| `COMMUNITY` | engagement, community_growth, retention, brand_loyalty |
| `PR` | brand_awareness, reach, credibility, traffic |
| `OUTREACH` | lead_generation, conversions, meetings_booked, replies |
| `PAID_SEARCH` | conversions, traffic, lead_generation, brand_awareness, sales |
| `PARTNERSHIP` | user_acquisition, brand_awareness, reach, co_marketing |

### Key Methods

| Method | Description |
|--------|-------------|
| `create_campaign(growth_goal_id, name, campaign_type, platform, objective='', **kwargs)` | Create a new campaign. Objective is validated against `CAMPAIGN_OBJECTIVES` for the given type. |
| `get_campaign(campaign_id)` | Retrieve a campaign by ID. Returns `None` if not found. |
| `list_campaigns(growth_goal_id=None, status=None, campaign_type=None, platform=None)` | List campaigns with optional filters. Returns list of `Campaign` dataclasses. |
| `update_campaign(campaign_id, **updates)` | Update one or more campaign fields (name, objective, platform, budget, bid_strategy, etc.). Validates objectives and bid strategies. |
| `update_campaign_status(campaign_id, status)` | Transition campaign status. Valid transitions: DRAFT→ACTIVE, ACTIVE→PAUSED, PAUSED→ACTIVE, ACTIVE→COMPLETED, COMPLETED→ARCHIVED. |
| `pause_campaign(campaign_id)` | Set campaign status to `PAUSED`. |
| `resume_campaign(campaign_id)` | Resume a paused campaign (PAUSED→ACTIVE). Raises `ValueError` if not in PAUSED status. |
| `launch_campaign(campaign_id)` | Launch a campaign. **Requires DRAFT or SCHEDULED status**. Platform-specific logic for PAID_SOCIAL, ORGANIC_SOCIAL, and EMAIL. Changes status to ACTIVE. |
| `record_performance(performance)` | Record a `CampaignPerformance` snapshot. Linked to campaign via FK. |
| `get_performance_history(campaign_id, start_date=None, end_date=None)` | Retrieve performance history as list of `CampaignPerformance`. |
| `get_campaign_roi(campaign_id)` | Calculate ROI from performance history. Returns `{roi, roas, cpa, total_spend, total_conversions, total_revenue}`. Returns zeros if no performance data exists. |
| `optimize_campaign(campaign_id, optimization)` | Apply optimizations: budget_usd, targeting, bid_strategy, creative_assets. Updates DB and appends audit entry. |
| `delete_campaign(campaign_id)` | **Hard delete** — removes campaign row from `campaigns` table. Appends audit entry. |
| `init_campaign_performance_table(db)` | Ensure `campaign_performance` table exists with proper schema and indexes. |

### Supporting Types

- **`Campaign`** (dataclass): id, growth_goal_id, name, campaign_type, platform, status, objective, targeting, creative_assets, budget_usd, spent_usd, bid_strategy, start_date, end_date, schedule, metrics, metadata, created_at, updated_at
- **`CampaignPerformance`** (dataclass): campaign_id, date, impressions, reach, clicks, ctr, cpc, cpm, conversions, conversion_rate, cost_per_conversion, spend, roas, engagement, engagement_rate, video_views, video_completion_rate, leads, cost_per_lead, custom_metrics

---

## Verification Proof

All 15 campaign types and 14 platforms have been verified against `growth.db` with the following results:

### Campaign Types (15/15 ✓)
- All 15 types create successfully with valid objectives
- Valid objectives mapped per campaign type (OUTREACH and PAID_SEARCH previously missing, now added)
- CRUD operations (create, read, update, delete, list) all pass
- Status transitions DRAFT→ACTIVE→PAUSED→ACTIVE→COMPLETED→ARCHIVED all verified
- Metrics update, performance recording, and ROI calculation all pass
- Optimization updates local DB correctly
- Launch functionality works for DRAFT/SCHEDULED campaigns

### Platforms (14/14 ✓)
All 14 platforms verified: Facebook, Instagram, Threads, Twitter, X, LinkedIn, TikTok, YouTube, Reddit, Discord, Telegram, WhatsApp Business, Snapchat, Pinterest

### CRUD Operations (all ✓)
- **Create**: All 15 campaign types create successfully
- **Read**: get_campaign and list_campaigns with filters all work
- **Update**: update_campaign and update_campaign_metrics work correctly
- **Delete**: delete_campaign (hard delete) removes campaign from DB
- **List**: Filters by goal, status, type, and platform all work

### Additional Features (all ✓)
- Status transitions: All valid transitions verified
- Metrics: impressions, clicks, ctr, cpc, spend, conversions recorded and retrievable
- Performance: record_performance and get_performance_history work
- ROI: Calculated from performance history (requires recorded data)
- Optimization: budget, targeting, bid_strategy, creative_assets all apply
- Launch: DRAFT→ACTIVE and SCHEDULED→ACTIVE transitions verified
- Delete: Hard delete with audit chaining

### Database Schema
- `campaigns` table: FK reference to `growth_goals(id)`
- `audit` table: FK reference to `goals(id)` — test setup must insert growth goals into **both** `goals` and `growth_goals` tables
- `campaign_performance` table: Created by `init_campaign_performance_table()`, linked via `campaign_id REFERENCES campaigns(id)`
- Database uses WAL mode, FK enforcement enabled, busy_timeout=5000ms

### Known Behaviors
- **ROI**: Returns `{roi: 0, roas: 0, cpa: 0, total_spend: 0, total_conversions: 0}` when no performance history exists. Requires `record_performance()` calls first.
- **Launch**: Only works from DRAFT or SCHEDULED status. Raises `ValueError` if campaign is already ACTIVE, PAUSED, COMPLETED, or ARCHIVED.
- **Delete**: Hard delete removes the campaign row; does not cascade to performance history (performance retained for audit/analytics).

### Integration Points
- `forgehand_warden.db.Database` — WAL mode, connection pooling, FK enforcement
- `forgehand_warden.audit.AuditChain` — SHA256 hash-chained audit entries, references `goals(id)`
- `forgehand_growth.social_accounts.SocialAccountManager` — Platform account management, posting via `post_content()`

---
*Generated by CAMPAIGN-01, the growth marketing agent. All 15 campaign types and 14 platforms verified operational.*