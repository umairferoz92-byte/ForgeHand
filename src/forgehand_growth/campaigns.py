#!/usr/bin/env python3
"""
Campaign Manager - Manages marketing campaigns across platforms.
Supports paid ads, organic content, influencer campaigns, email, push notifications.
"""

import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from forgehand_warden.db import Database
from forgehand_warden.audit import AuditChain
from .social_accounts import SocialAccountManager, SocialPlatform


class CampaignType(str, Enum):
    """Types of marketing campaigns."""
    PAID_SOCIAL = "paid_social"           # Meta Ads, Twitter Ads, LinkedIn Ads, TikTok Ads
    ORGANIC_SOCIAL = "organic_social"     # Regular posts, stories, reels, threads
    INFLUENCER = "influencer"             # Influencer collaborations, UGC
    EMAIL = "email"                       # Email marketing, newsletters
    PUSH = "push"                         # Push notifications, in-app messages
    SMS = "sms"                           # SMS marketing
    SEO = "seo"                           # Search engine optimization
    ASO = "aso"                           # App store optimization
    CONTENT = "content"                   # Blog posts, videos, podcasts
    REFERRAL = "referral"                 # Referral programs, affiliate
    COMMUNITY = "community"               # Discord, Reddit, forums, events
    PR = "pr"                             # Press releases, media outreach
    OUTREACH = "outreach"               # Cold outreach, DMs, email sequences
    PAID_SEARCH = "paid_search"          # Google Ads, Bing Ads, search marketing
    PARTNERSHIP = "partnership"           # Co-marketing, integrations


class CampaignStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"
    ARCHIVED = "archived"  # soft-deleted; retained for history/reporting


@dataclass
class Campaign:
    """Marketing campaign representation."""
    id: str
    growth_goal_id: str
    name: str
    campaign_type: CampaignType
    platform: SocialPlatform
    status: CampaignStatus = CampaignStatus.DRAFT
    objective: str = ""  # awareness, traffic, conversions, engagement, leads, sales
    targeting: Dict[str, Any] = field(default_factory=dict)  # demographics, interests, behaviors
    creative_assets: List[Dict] = field(default_factory=list)  # images, videos, copy variations
    budget_usd: float = 0.0
    spent_usd: float = 0.0
    bid_strategy: str = "auto"  # auto, manual_cpc, manual_cpm, target_cpa, target_roas
    start_date: Optional[float] = None
    end_date: Optional[float] = None
    schedule: Dict[str, Any] = field(default_factory=dict)  # recurring, specific times, frequency cap
    metrics: Dict[str, float] = field(default_factory=dict)  # impressions, clicks, conversions, etc.
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "growth_goal_id": self.growth_goal_id,
            "name": self.name,
            "campaign_type": self.campaign_type.value,
            "platform": self.platform.value,
            "status": self.status.value,
            "objective": self.objective,
            "targeting": self.targeting,
            "creative_assets": self.creative_assets,
            "budget_usd": self.budget_usd,
            "spent_usd": self.spent_usd,
            "bid_strategy": self.bid_strategy,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "schedule": self.schedule,
            "metrics": self.metrics,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class CampaignPerformance:
    """Campaign performance snapshot."""
    campaign_id: str
    date: float
    impressions: int = 0
    reach: int = 0
    clicks: int = 0
    ctr: float = 0.0
    cpc: float = 0.0
    cpm: float = 0.0
    conversions: int = 0
    conversion_rate: float = 0.0
    cost_per_conversion: float = 0.0
    spend: float = 0.0
    roas: float = 0.0  # Return on ad spend
    engagement: int = 0
    engagement_rate: float = 0.0
    video_views: int = 0
    video_completion_rate: float = 0.0
    leads: int = 0
    cost_per_lead: float = 0.0
    custom_metrics: Dict[str, float] = field(default_factory=dict)


class CampaignManager:
    """
    Manages marketing campaigns across platforms.
    Handles creation, scheduling, optimization, and performance tracking.
    """
    
    CAMPAIGN_OBJECTIVES = {
        CampaignType.PAID_SOCIAL: [
            "brand_awareness", "reach", "traffic", "engagement",
            "app_installs", "video_views", "lead_generation",
            "conversions", "catalog_sales", "store_traffic"
        ],
        CampaignType.ORGANIC_SOCIAL: [
            "engagement", "community_growth", "brand_awareness", "traffic"
        ],
        CampaignType.INFLUENCER: [
            "brand_awareness", "reach", "engagement", "conversions", "ugc"
        ],
        CampaignType.EMAIL: [
            "engagement", "conversions", "retention", "reactivation"
        ],
        CampaignType.SEO: [
            "organic_traffic", "keyword_rankings", "conversions"
        ],
        CampaignType.ASO: [
            "app_store_visits", "installs", "keyword_rankings", "ratings"
        ],
        CampaignType.CONTENT: [
            "brand_awareness", "traffic", "lead_generation", "engagement", "education"
        ],
        CampaignType.PUSH: [
            "engagement", "retention", "reactivation", "conversions"
        ],
        CampaignType.SMS: [
            "conversions", "retention", "reactivation", "promotions"
        ],
        CampaignType.REFERRAL: [
            "user_acquisition", "conversions", "viral_growth"
        ],
        CampaignType.COMMUNITY: [
            "engagement", "community_growth", "retention", "brand_loyalty"
        ],
        CampaignType.PR: [
            "brand_awareness", "reach", "credibility", "traffic"
        ],
        CampaignType.OUTREACH: [
            "lead_generation", "conversions", "meetings_booked", "replies"
        ],
        CampaignType.PAID_SEARCH: [
            "conversions", "traffic", "lead_generation", "brand_awareness", "sales"
        ],
        CampaignType.PARTNERSHIP: [
            "user_acquisition", "brand_awareness", "reach", "co_marketing"
        ],
    }
    
    BID_STRATEGIES = ("auto", "manual_cpc", "manual_cpm", "target_cpa", "target_roas")

    #: Fields accepted by :meth:`update_campaign`.
    UPDATABLE_FIELDS = frozenset({
        "name", "campaign_type", "platform", "objective", "targeting",
        "creative_assets", "budget_usd", "bid_strategy", "start_date",
        "end_date", "schedule",
    })

    def __init__(self, db: Database, audit_chain: AuditChain, social_manager: SocialAccountManager):
        self.db = db
        self.audit = audit_chain
        self.social = social_manager
        # Ensure the performance table exists so record_performance works on any DB.
        init_campaign_performance_table(db)

    def _validate_objective(self, campaign_type: CampaignType, objective: str) -> None:
        """Raise ValueError if objective is not valid for the campaign type."""
        if not objective:
            return
        valid = self.CAMPAIGN_OBJECTIVES.get(campaign_type, [])
        if valid and objective not in valid:
            raise ValueError(
                f"Invalid objective '{objective}' for campaign type "
                f"{campaign_type.value}. Valid: {valid}"
            )

    def _validate_bid_strategy(self, bid_strategy: str) -> None:
        if bid_strategy not in self.BID_STRATEGIES:
            raise ValueError(
                f"Invalid bid_strategy '{bid_strategy}'. Valid: {list(self.BID_STRATEGIES)}"
            )

    def create_campaign(
        self,
        growth_goal_id: str,
        name: str,
        campaign_type: CampaignType,
        platform: SocialPlatform,
        objective: str = "",
        targeting: Dict[str, Any] = None,
        creative_assets: List[Dict] = None,
        budget_usd: float = 0.0,
        bid_strategy: str = "auto",
        start_date: Optional[float] = None,
        end_date: Optional[float] = None,
        schedule: Dict[str, Any] = None,
    ) -> Campaign:
        """Create a new marketing campaign."""
        # Validate objective
        valid_objectives = self.CAMPAIGN_OBJECTIVES.get(campaign_type, [])
        if objective and objective not in valid_objectives:
            raise ValueError(f"Invalid objective '{objective}' for campaign type {campaign_type.value}. Valid: {valid_objectives}")
        self._validate_bid_strategy(bid_strategy)
        if budget_usd < 0:
            raise ValueError("budget_usd must be >= 0")
        
        campaign = Campaign(
            id=str(uuid.uuid4()),
            growth_goal_id=growth_goal_id,
            name=name,
            campaign_type=campaign_type,
            platform=platform,
            objective=objective,
            targeting=targeting or {},
            creative_assets=creative_assets or [],
            budget_usd=budget_usd,
            bid_strategy=bid_strategy,
            start_date=start_date,
            end_date=end_date,
            schedule=schedule or {},
        )
        
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO campaigns (
                    id, growth_goal_id, name, campaign_type, platform, status, objective,
                    targeting, creative_assets, budget_usd, spent_usd, bid_strategy,
                    start_date, end_date, schedule, metrics, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                campaign.id, campaign.growth_goal_id, campaign.name,
                campaign.campaign_type.value, campaign.platform.value,
                campaign.status.value, campaign.objective,
                json.dumps(campaign.targeting), json.dumps(campaign.creative_assets),
                campaign.budget_usd, campaign.spent_usd, campaign.bid_strategy,
                campaign.start_date, campaign.end_date,
                json.dumps(campaign.schedule), json.dumps(campaign.metrics),
                campaign.created_at, campaign.updated_at,
            ))
        
        self.audit.append(
            kind="campaign_created",
            agent_id="campaign_manager",
            detail={
                "campaign_id": campaign.id,
                "name": campaign.name,
                "type": campaign.campaign_type.value,
                "platform": campaign.platform.value,
                "budget": campaign.budget_usd,
            },
            goal_id=growth_goal_id,
        )
        return campaign
    
    def get_campaign(self, campaign_id: str) -> Optional[Campaign]:
        """Get a campaign by ID."""
        row = self.db.fetchone("SELECT * FROM campaigns WHERE id = ?", (campaign_id,))
        if not row:
            return None
        return self._row_to_campaign(row)
    
    def list_campaigns(
        self,
        growth_goal_id: Optional[str] = None,
        status: Optional[CampaignStatus] = None,
        campaign_type: Optional[CampaignType] = None,
        platform: Optional[SocialPlatform] = None,
    ) -> List[Campaign]:
        """List campaigns with optional filters."""
        query = "SELECT * FROM campaigns WHERE 1=1"
        params = []
        if growth_goal_id:
            query += " AND growth_goal_id = ?"
            params.append(growth_goal_id)
        if status:
            query += " AND status = ?"
            params.append(status.value)
        if campaign_type:
            query += " AND campaign_type = ?"
            params.append(campaign_type.value)
        if platform:
            query += " AND platform = ?"
            params.append(platform.value)
        query += " ORDER BY created_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_campaign(row) for row in rows]
    
    def update_campaign_status(self, campaign_id: str, status: CampaignStatus) -> Campaign:
        """Update campaign status."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        campaign.status = status
        campaign.updated_at = time.time()
        
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE campaigns SET status = ?, updated_at = ? WHERE id = ?
            """, (status.value, campaign.updated_at, campaign_id))
        
        self.audit.append(
            goal_id=campaign.growth_goal_id,
            agent_id="campaign_manager",
            kind="campaign_status_changed",
            detail={"campaign_id": campaign_id, "new_status": status.value},
        )
        return campaign
    
    def update_campaign_metrics(self, campaign_id: str, metrics: Dict[str, float]) -> Campaign:
        """Update campaign performance metrics."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        campaign.metrics.update(metrics)
        campaign.updated_at = time.time()
        
        # Update spent_usd if provided
        if "spend" in metrics:
            campaign.spent_usd = metrics["spend"]

        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE campaigns SET metrics = ?, spent_usd = ?, updated_at = ? WHERE id = ?
            """, (json.dumps(campaign.metrics), campaign.spent_usd, campaign.updated_at, campaign_id))

        return campaign

    def update_campaign(self, campaign_id: str, **updates: Any) -> Campaign:
        """Update one or more campaign fields (name, objective, platform, budget, etc.)."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")

        unknown = set(updates) - self.UPDATABLE_FIELDS
        if unknown:
            raise ValueError(f"Unknown campaign fields: {sorted(unknown)}")
        if not updates:
            return campaign

        if "campaign_type" in updates:
            campaign_type = CampaignType(updates["campaign_type"])
            self._validate_objective(campaign_type, campaign.objective)
            setattr(campaign, "campaign_type", campaign_type)
        if "objective" in updates:
            self._validate_objective(campaign.campaign_type, updates["objective"])
            setattr(campaign, "objective", updates["objective"])
        if "targeting" in updates:
            setattr(campaign, "targeting", dict(updates["targeting"]) if updates["targeting"] else {})
        if "creative_assets" in updates:
            setattr(campaign, "creative_assets", list(updates["creative_assets"]) if updates["creative_assets"] else [])
        if "schedule" in updates:
            setattr(campaign, "schedule", dict(updates["schedule"]) if updates["schedule"] else {})
        if "budget_usd" in updates:
            value = float(updates["budget_usd"])
            if value < 0:
                raise ValueError("budget_usd must be >= 0")
            setattr(campaign, "budget_usd", value)
        if "bid_strategy" in updates:
            self._validate_bid_strategy(updates["bid_strategy"])
            setattr(campaign, "bid_strategy", updates["bid_strategy"])
        if "start_date" in updates:
            setattr(campaign, "start_date", updates["start_date"])
        if "end_date" in updates:
            setattr(campaign, "end_date", updates["end_date"])
        if "platform" in updates:
            setattr(campaign, "platform", SocialPlatform(updates["platform"]))
        if "name" in updates:
            setattr(campaign, "name", updates["name"])

        campaign.updated_at = time.time()

        assignments = []
        params = []
        for field_name, value in updates.items():
            assignments.append(f"{field_name} = ?")
            if field_name in ("targeting", "schedule"):
                params.append(json.dumps(value))
            elif isinstance(value, Enum):
                params.append(value.value)
            else:
                params.append(value)
        assignments.append("updated_at = ?")
        params.append(campaign.updated_at)
        params.append(campaign_id)

        with self.db.transaction() as conn:
            # Explicitly validate field names against a whitelist to prevent SQL injection
            allowed_fields = {
                "name", "platform", "status", "budget_usd", "spent_usd", 
                "bid_strategy", "start_date", "end_date", "targeting", "schedule"
            }
            
            clean_assignments = []
            clean_params = []
            for field_name, value in updates.items():
                if field_name not in allowed_fields:
                    continue
                
                clean_assignments.append(f"{field_name} = ?")
                if field_name in ("targeting", "schedule"):
                    clean_params.append(json.dumps(value))
                elif isinstance(value, Enum):
                    clean_params.append(value.value)
                else:
                    clean_params.append(value)
            
            clean_assignments.append("updated_at = ?")
            clean_params.append(campaign.updated_at)
            clean_params.append(campaign_id)
            
            if not clean_assignments:
                return campaign

            conn.execute(
                f"UPDATE campaigns SET {', '.join(clean_assignments)} WHERE id = ?", 
                tuple(clean_params)
            )

        self.audit.append(
            kind="campaign_updated",
            agent_id="campaign_manager",
            detail={"campaign_id": campaign_id, "fields": sorted(updates)},
            goal_id=campaign.growth_goal_id,
        )
        return campaign
    
    def record_performance(self, performance: CampaignPerformance) -> None:
        """Record a performance snapshot for a campaign."""
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT INTO campaign_performance (
                    id, campaign_id, date, impressions, reach, clicks, ctr, cpc, cpm,
                    conversions, conversion_rate, cost_per_conversion, spend, roas,
                    engagement, engagement_rate, video_views, video_completion_rate,
                    leads, cost_per_lead, custom_metrics
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()), performance.campaign_id, performance.date,
                performance.impressions, performance.reach, performance.clicks,
                performance.ctr, performance.cpc, performance.cpm,
                performance.conversions, performance.conversion_rate,
                performance.cost_per_conversion, performance.spend, performance.roas,
                performance.engagement, performance.engagement_rate,
                performance.video_views, performance.video_completion_rate,
                performance.leads, performance.cost_per_lead,
                json.dumps(performance.custom_metrics),
            ))
    
    def get_performance_history(
        self,
        campaign_id: str,
        start_date: Optional[float] = None,
        end_date: Optional[float] = None,
    ) -> List[CampaignPerformance]:
        """Get performance history for a campaign."""
        query = "SELECT * FROM campaign_performance WHERE campaign_id = ?"
        params = [campaign_id]
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        query += " ORDER BY date ASC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_performance(row) for row in rows]
    
    def launch_campaign(self, campaign_id: str) -> Campaign:
        """Launch a campaign (change status to ACTIVE or SCHEDULED)."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        if campaign.status not in (CampaignStatus.DRAFT, CampaignStatus.SCHEDULED):
            raise ValueError(f"Cannot launch campaign in status {campaign.status.value}")
        
        # Platform-specific launch logic
        if campaign.campaign_type == CampaignType.PAID_SOCIAL:
            return self._launch_paid_campaign(campaign)
        elif campaign.campaign_type == CampaignType.ORGANIC_SOCIAL:
            return self._launch_organic_campaign(campaign)
        elif campaign.campaign_type == CampaignType.EMAIL:
            return self._launch_email_campaign(campaign)
        
        # Default: just change status
        return self.update_campaign_status(campaign_id, CampaignStatus.ACTIVE)
    
    def _launch_paid_campaign(self, campaign: Campaign) -> Campaign:
        """Launch a paid social campaign via platform Ads API."""
        # This would integrate with Meta Marketing API, Twitter Ads API, LinkedIn Ads API, etc.
        # Placeholder for platform-specific implementation
        return self.update_campaign_status(campaign.id, CampaignStatus.ACTIVE)
    
    def _launch_organic_campaign(self, campaign: Campaign) -> Campaign:
        """Launch an organic social campaign (schedule posts)."""
        # Schedule posts via social account manager
        accounts = self.social.list_accounts(
            growth_goal_id=campaign.growth_goal_id,
            platform=campaign.platform
        )
        if not accounts:
            raise ValueError(f"No {campaign.platform.value} accounts connected for this goal")
        
        # Schedule posts based on campaign schedule
        for asset in campaign.creative_assets:
            for account in accounts:
                self.social.post_content(
                    account_id=account.id,
                    content=asset.get("copy", ""),
                    media_urls=asset.get("media_urls", []),
                    link=asset.get("link"),
                    scheduled_at=asset.get("scheduled_at"),
                )
        
        return self.update_campaign_status(campaign.id, CampaignStatus.ACTIVE)
    
    def _launch_email_campaign(self, campaign: Campaign) -> Campaign:
        """Launch an email campaign."""
        # Integrate with email service (SendGrid, Mailgun, etc.)
        return self.update_campaign_status(campaign.id, CampaignStatus.ACTIVE)
    
    def pause_campaign(self, campaign_id: str) -> Campaign:
        """Pause a running campaign."""
        return self.update_campaign_status(campaign_id, CampaignStatus.PAUSED)
    
    def resume_campaign(self, campaign_id: str) -> Campaign:
        """Resume a paused campaign."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        if campaign.status != CampaignStatus.PAUSED:
            raise ValueError(f"Can only resume paused campaigns, current status: {campaign.status.value}")
        return self.update_campaign_status(campaign_id, CampaignStatus.ACTIVE)
    
    def optimize_campaign(self, campaign_id: str, optimization: Dict[str, Any]) -> Campaign:
        """Apply optimization to a campaign (budget, targeting, bid, creative)."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        # Apply optimizations
        if "budget_usd" in optimization:
            campaign.budget_usd = optimization["budget_usd"]
        if "targeting" in optimization:
            campaign.targeting.update(optimization["targeting"])
        if "bid_strategy" in optimization:
            campaign.bid_strategy = optimization["bid_strategy"]
        if "creative_assets" in optimization:
            campaign.creative_assets = optimization["creative_assets"]
        
        campaign.updated_at = time.time()
        
        with self.db.transaction() as conn:
            conn.execute("""
                UPDATE campaigns SET 
                    budget_usd = ?, targeting = ?, bid_strategy = ?, 
                    creative_assets = ?, updated_at = ? WHERE id = ?
            """, (
                campaign.budget_usd, json.dumps(campaign.targeting),
                campaign.bid_strategy, json.dumps(campaign.creative_assets),
                campaign.updated_at, campaign_id,
            ))
        
        # Platform-specific optimization API calls would go here
        
        self.audit.append(
            goal_id=campaign.growth_goal_id,
            agent_id="campaign_manager",
            kind="campaign_optimized",
            detail={"campaign_id": campaign_id, "optimization": optimization},
        )
        return campaign
    
    def get_campaign_roi(self, campaign_id: str) -> Dict[str, float]:
        """Calculate ROI metrics for a campaign."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        performance = self.get_performance_history(campaign_id)
        if not performance:
            return {"roi": 0, "roas": 0, "cpa": 0, "total_spend": 0, "total_conversions": 0}
        
        total_spend = sum(p.spend for p in performance)
        total_conversions = sum(p.conversions for p in performance)
        total_revenue = sum(p.spend * p.roas for p in performance) if any(p.roas for p in performance) else 0
        
        return {
            "roi": ((total_revenue - total_spend) / total_spend * 100) if total_spend > 0 else 0,
            "roas": total_revenue / total_spend if total_spend > 0 else 0,
            "cpa": total_spend / total_conversions if total_conversions > 0 else 0,
            "total_spend": total_spend,
            "total_conversions": total_conversions,
            "total_revenue": total_revenue,
        }

    def delete_campaign(self, campaign_id: str) -> bool:
        """Hard delete a campaign from the database."""
        campaign = self.get_campaign(campaign_id)
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        growth_goal_id = campaign.growth_goal_id
        
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM campaigns WHERE id = ?", (campaign_id,))
        
        self.audit.append(
            goal_id=growth_goal_id,
            agent_id="campaign_manager",
            kind="campaign_deleted",
            detail={"campaign_id": campaign_id, "name": campaign.name},
        )
        return True

    def _row_to_campaign(self, row) -> Campaign:
        return Campaign(
            id=row["id"],
            growth_goal_id=row["growth_goal_id"],
            name=row["name"],
            campaign_type=CampaignType(row["campaign_type"]),
            platform=SocialPlatform(row["platform"]),
            status=CampaignStatus(row["status"]),
            objective=row["objective"],
            targeting=json.loads(row["targeting"]),
            creative_assets=json.loads(row["creative_assets"]),
            budget_usd=row["budget_usd"],
            spent_usd=row["spent_usd"],
            bid_strategy=row["bid_strategy"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            schedule=json.loads(row["schedule"]),
            metrics=json.loads(row["metrics"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
    
    def _row_to_performance(self, row) -> CampaignPerformance:
        return CampaignPerformance(
            campaign_id=row["campaign_id"],
            date=row["date"],
            impressions=row["impressions"],
            reach=row["reach"],
            clicks=row["clicks"],
            ctr=row["ctr"],
            cpc=row["cpc"],
            cpm=row["cpm"],
            conversions=row["conversions"],
            conversion_rate=row["conversion_rate"],
            cost_per_conversion=row["cost_per_conversion"],
            spend=row["spend"],
            roas=row["roas"],
            engagement=row["engagement"],
            engagement_rate=row["engagement_rate"],
            video_views=row["video_views"],
            video_completion_rate=row["video_completion_rate"],
            leads=row["leads"],
            cost_per_lead=row["cost_per_lead"],
            custom_metrics=json.loads(row["custom_metrics"]),
        )


# Ensure campaign_performance table exists
def init_campaign_performance_table(db: Database):
    with db.transaction() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS campaign_performance (
                id TEXT PRIMARY KEY,
                campaign_id TEXT REFERENCES campaigns(id),
                date REAL NOT NULL,
                impressions INTEGER DEFAULT 0,
                reach INTEGER DEFAULT 0,
                clicks INTEGER DEFAULT 0,
                ctr REAL DEFAULT 0.0,
                cpc REAL DEFAULT 0.0,
                cpm REAL DEFAULT 0.0,
                conversions INTEGER DEFAULT 0,
                conversion_rate REAL DEFAULT 0.0,
                cost_per_conversion REAL DEFAULT 0.0,
                spend REAL DEFAULT 0.0,
                roas REAL DEFAULT 0.0,
                engagement INTEGER DEFAULT 0,
                engagement_rate REAL DEFAULT 0.0,
                video_views INTEGER DEFAULT 0,
                video_completion_rate REAL DEFAULT 0.0,
                leads INTEGER DEFAULT 0,
                cost_per_lead REAL DEFAULT 0.0,
                custom_metrics TEXT NOT NULL DEFAULT '{}'
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_campaign_perf_campaign ON campaign_performance(campaign_id)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_campaign_perf_date ON campaign_performance(date)
        """)