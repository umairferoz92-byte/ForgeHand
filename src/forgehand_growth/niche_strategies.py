#!/usr/bin/env python3
"""
Niche Strategy Engine - Provides niche-specific growth strategies and tactics.
Covers SaaS, E-commerce, Mobile Apps, Content, FinTech, HealthTech, EdTech, etc.
"""

import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from forgehand_warden.db import Database
from .growth_engine import GrowthGoal, GrowthStatus
from .campaigns import CampaignType, CampaignManager
from .social_accounts import SocialAccountManager, SocialPlatform


class NicheType(str, Enum):
    """Supported niche types with specialized strategies."""
    SAAS = "saas"                    # B2B/B2C Software as a Service
    ECOMMERCE = "ecommerce"          # Online stores, D2C brands
    MOBILE_APP = "mobile_app"        # iOS/Android apps
    CONTENT = "content"              # Blogs, newsletters, YouTube, podcasts
    FINTECH = "fintech"              # Financial technology, payments, crypto
    HEALTHTECH = "healthtech"        # Digital health, telemedicine, wellness
    EDTECH = "edtech"                # Online courses, LMS, training
    MARKETPLACE = "marketplace"      # Two-sided platforms
    GAMING = "gaming"                # Mobile/PC/console games
    CRYPTO = "crypto"                # Web3, DeFi, NFTs, DAOs
    AI_ML = "ai_ml"                  # AI products, ML tools, data platforms
    DEVTOOLS = "devtools"            # Developer tools, APIs, infrastructure
    PRODUCTIVITY = "productivity"    # Notion-like, project management, note-taking
    SOCIAL = "social"                # Social networks, communities, dating
    TRAVEL = "travel"                # Travel booking, experiences, nomad tools
    REAL_ESTATE = "real_estate"      # PropTech, rental, property management


@dataclass
class Tactic:
    """Individual growth tactic within a strategy."""
    name: str
    description: str
    campaign_type: CampaignType
    platform: SocialPlatform
    objective: str
    targeting: Dict[str, Any] = field(default_factory=dict)
    budget_usd: float = 0.0
    effort_level: str = "medium"  # low, medium, high
    expected_impact: str = "medium"  # low, medium, high
    timeline_weeks: int = 4
    dependencies: List[str] = field(default_factory=list)  # other tactic names
    kpis: List[str] = field(default_factory=list)
    creative_requirements: List[str] = field(default_factory=list)


@dataclass
class StrategyPhase:
    """A phase in the growth strategy."""
    name: str
    description: str
    order: int
    duration_weeks: int
    tactics: List[Tactic] = field(default_factory=list)
    entry_criteria: Dict[str, Any] = field(default_factory=dict)
    exit_criteria: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NicheStrategy:
    """Complete growth strategy for a niche."""
    id: str
    niche_type: NicheType
    name: str
    description: str
    phases: List[StrategyPhase] = field(default_factory=list)
    benchmarks: Dict[str, float] = field(default_factory=dict)  # Industry benchmarks
    recommended_stack: Dict[str, str] = field(default_factory=dict)  # Tech stack recommendations
    key_metrics: List[str] = field(default_factory=list)
    common_pitfalls: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class StrategyPlan:
    """Generated execution plan for a specific goal."""
    goal_id: str
    strategy_id: str
    tactics: List[Tactic] = field(default_factory=list)
    timeline: Dict[str, Any] = field(default_factory=dict)
    budget_allocation: Dict[str, float] = field(default_factory=dict)
    milestones: List[Dict[str, Any]] = field(default_factory=list)
    risk_assessment: Dict[str, Any] = field(default_factory=dict)


class NicheStrategyEngine:
    """
    Provides niche-specific growth strategies, tactics, and benchmarks.
    Generates customized execution plans based on goal parameters.
    """
    
    def __init__(self, db: Database):
        self.db = db
        self._strategies: Dict[NicheType, NicheStrategy] = {}
        self._init_schema()
        self._load_builtin_strategies()
    
    def _init_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS niche_strategies (
                    id TEXT PRIMARY KEY,
                    niche_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    phases TEXT NOT NULL DEFAULT '[]',
                    benchmarks TEXT NOT NULL DEFAULT '{}',
                    recommended_stack TEXT NOT NULL DEFAULT '{}',
                    key_metrics TEXT NOT NULL DEFAULT '[]',
                    common_pitfalls TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_niche_strategies_type ON niche_strategies(niche_type)
            """)
    
    def _load_builtin_strategies(self):
        """Load built-in strategies for each niche type."""
        for niche_type in NicheType:
            strategy = self._create_builtin_strategy(niche_type)
            self._strategies[niche_type] = strategy
            self._save_strategy(strategy)
    
    def _create_builtin_strategy(self, niche_type: NicheType) -> NicheStrategy:
        """Create built-in strategy for a niche type."""
        builders = {
            NicheType.SAAS: self._build_saas_strategy,
            NicheType.ECOMMERCE: self._build_ecommerce_strategy,
            NicheType.MOBILE_APP: self._build_mobile_app_strategy,
            NicheType.CONTENT: self._build_content_strategy,
            NicheType.FINTECH: self._build_fintech_strategy,
            NicheType.HEALTHTECH: self._build_healthtech_strategy,
            NicheType.EDTECH: self._build_edtech_strategy,
            NicheType.MARKETPLACE: self._build_marketplace_strategy,
            NicheType.GAMING: self._build_gaming_strategy,
            NicheType.CRYPTO: self._build_crypto_strategy,
            NicheType.AI_ML: self._build_ai_ml_strategy,
            NicheType.DEVTOOLS: self._build_devtools_strategy,
            NicheType.PRODUCTIVITY: self._build_productivity_strategy,
            NicheType.SOCIAL: self._build_social_strategy,
            NicheType.TRAVEL: self._build_travel_strategy,
            NicheType.REAL_ESTATE: self._build_real_estate_strategy,
        }
        
        builder = builders.get(niche_type, self._build_generic_strategy)
        return builder()
    
    def _build_saas_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.SAAS,
            name="SaaS Growth Playbook",
            description="B2B/B2C SaaS growth strategy: Product-led growth → Sales-assisted → Enterprise",
            phases=[
                StrategyPhase(
                    name="Foundation & Validation",
                    description="Validate problem-solution fit, build MVP, get first 10-50 users",
                    order=1,
                    duration_weeks=4,
                    tactics=[
                        Tactic("Landing Page + Waitlist", "High-converting landing page with waitlist capture",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "lead_generation",
                               budget_usd=500, effort_level="low", expected_impact="high",
                               kpis=["waitlist_signups", "conversion_rate"]),
                        Tactic("Founder-led Sales", "Direct outreach to ideal customers, demo calls",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "lead_generation",
                               budget_usd=0, effort_level="high", expected_impact="high",
                               kpis=["demos_booked", "close_rate"]),
                        Tactic("Product Hunt Launch", "Launch on Product Hunt for initial traction",
                               CampaignType.ORGANIC_SOCIAL, SocialPlatform.TWITTER, "brand_awareness",
                               budget_usd=100, effort_level="medium", expected_impact="medium",
                               kpis=["upvotes", "signups", "traffic"]),
                        Tactic("Content Marketing - SEO", "Technical blog posts targeting high-intent keywords",
                               CampaignType.SEO, SocialPlatform.LINKEDIN, "organic_traffic",
                               budget_usd=1000, effort_level="high", expected_impact="high",
                               timeline_weeks=12, kpis=["organic_traffic", "keyword_rankings"]),
                    ],
                    exit_criteria={"waitlist": 100, "paying_customers": 5},
                ),
                StrategyPhase(
                    name="Product-Led Growth",
                    description="Self-serve onboarding, viral loops, activation optimization",
                    order=2,
                    duration_weeks=8,
                    tactics=[
                        Tactic("Free Tier / Freemium", "Launch free tier with usage limits",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "engagement",
                               budget_usd=0, effort_level="high", expected_impact="high",
                               kpis=["free_signups", "activation_rate", "upgrade_rate"]),
                        Tactic("Referral Program", "Viral referral loop with rewards",
                               CampaignType.REFERRAL, SocialPlatform.TWITTER, "engagement",
                               budget_usd=500, effort_level="medium", expected_impact="high",
                               kpis=["referral_signups", "viral_coefficient"]),
                        Tactic("Email Onboarding Sequence", "Behavioral email drip for activation",
                               CampaignType.EMAIL, SocialPlatform.LINKEDIN, "engagement",
                               budget_usd=200, effort_level="low", expected_impact="medium",
                               kpis=["email_open_rate", "activation_rate"]),
                        Tactic("LinkedIn Thought Leadership", "Founder/team posts about problem space",
                               CampaignType.ORGANIC_SOCIAL, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=0, effort_level="medium", expected_impact="medium",
                               kpis=["follower_growth", "inbound_demos"]),
                    ],
                    entry_criteria={"paying_customers": 10},
                    exit_criteria={"mrr": 5000, "churn_rate": "<5%"},
                ),
                StrategyPhase(
                    name="Scale & Paid Acquisition",
                    description="Paid channels, outbound sales, partnerships",
                    order=3,
                    duration_weeks=12,
                    tactics=[
                        Tactic("Google Search Ads", "High-intent keywords for bottom-of-funnel",
                               CampaignType.PAID_SOCIAL, SocialPlatform.TWITTER, "conversions",
                               budget_usd=5000, effort_level="medium", expected_impact="high",
                               kpis=["cac", "ltv_cac_ratio", "roas"]),
                        Tactic("LinkedIn Ads - Targeted", "Target decision makers at ICP companies",
                               CampaignType.PAID_SOCIAL, SocialPlatform.LINKEDIN, "lead_generation",
                               budget_usd=3000, effort_level="medium", expected_impact="high",
                               kpis=["lead_cost", "mql_to_sql_rate"]),
                        Tactic("Retargeting Campaigns", "Multi-touch retargeting across platforms",
                               CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=2000, effort_level="low", expected_impact="medium",
                               kpis=["retargeting_roas", "conversion_rate"]),
                        Tactic("Strategic Partnerships", "Integration partnerships, co-marketing",
                               CampaignType.PARTNERSHIP, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=1000, effort_level="high", expected_impact="high",
                               kpis=["partner_leads", "integration_usage"]),
                    ],
                    entry_criteria={"mrr": 10000, "ltv_cac_ratio": ">3"},
                    exit_criteria={"mrr": 100000, "payback_period": "<12 months"},
                ),
            ],
            benchmarks={
                "visitor_to_trial": 0.05,
                "trial_to_paid": 0.15,
                "monthly_churn": 0.03,
                "ltv_cac_ratio": 3.0,
                "payback_months": 12,
                "net_revenue_retention": 1.1,
                "expansion_revenue_pct": 0.2,
            },
            recommended_stack={
                "frontend": "Next.js / React",
                "backend": "Node.js / Python (FastAPI) / Go",
                "database": "PostgreSQL",
                "auth": "Clerk / Auth0 / Supabase Auth",
                "payments": "Stripe / Paddle",
                "email": "Resend / SendGrid / Customer.io",
                "analytics": "PostHog / Mixpanel / Amplitude",
                "error_tracking": "Sentry",
                "deployment": "Vercel / Railway / Fly.io / AWS",
            },
            key_metrics=["MRR", "ARR", "Churn Rate", "LTV/CAC", "Net Revenue Retention", "Activation Rate"],
            common_pitfalls=[
                "Building features nobody uses",
                "Ignoring churn early",
                "Underpricing",
                "No clear ICP",
                "Scaling paid before product-market fit",
            ],
        )
    
    def _build_ecommerce_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.ECOMMERCE,
            name="E-commerce D2C Growth Playbook",
            description="Direct-to-consumer brand growth: Paid social → Email/SMS retention → Omnichannel",
            phases=[
                StrategyPhase(
                    name="Launch & First Sales",
                    description="Validate product-market fit, get first 100 orders",
                    order=1,
                    duration_weeks=4,
                    tactics=[
                        Tactic("Meta Ads - Broad Testing", "Test creatives, audiences, angles",
                               CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=2000, effort_level="medium", expected_impact="high",
                               kpis=["cpa", "roas", "ctr"]),
                        Tactic("Influencer Seeding", "Gift product to micro-influencers for UGC",
                               CampaignType.INFLUENCER, SocialPlatform.INSTAGRAM, "brand_awareness",
                               budget_usd=500, effort_level="medium", expected_impact="high",
                               kpis=["ugc_pieces", "influencer_reach"]),
                        Tactic("Email Capture + Welcome Flow", "Popup + 5-email welcome sequence",
                               CampaignType.EMAIL, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=100, effort_level="low", expected_impact="high",
                               kpis=["email_capture_rate", "welcome_revenue"]),
                        Tactic("Organic TikTok/Reels", "Daily posting, trending formats",
                               CampaignType.ORGANIC_SOCIAL, SocialPlatform.TIKTOK, "brand_awareness",
                               budget_usd=0, effort_level="high", expected_impact="medium",
                               kpis=["followers", "video_views", "profile_visits"]),
                    ],
                    exit_criteria={"orders": 100, "roas": ">2.0"},
                ),
                StrategyPhase(
                    name="Scale Paid & Retention",
                    description="Optimize CAC, build retention loops, increase AOV",
                    order=2,
                    duration_weeks=8,
                    tactics=[
                        Tactic("Meta Ads - Advantage+ Shopping", "Automated campaign optimization",
                               CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=10000, effort_level="low", expected_impact="high",
                               kpis=["cpa", "roas", "spend_scale"]),
                        Tactic("Google Shopping + Search", "High-intent product searches",
                               CampaignType.PAID_SOCIAL, SocialPlatform.TWITTER, "conversions",
                               budget_usd=3000, effort_level="medium", expected_impact="high",
                               kpis=["roas", "conversion_rate"]),
                        Tactic("SMS Marketing", "Abandoned cart, back-in-stock, VIP",
                               CampaignType.SMS, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=300, effort_level="low", expected_impact="high",
                               kpis=["sms_revenue", "opt_in_rate"]),
                        Tactic("Post-Purchase Upsells", "One-click upsells, subscriptions",
                               CampaignType.CONTENT, SocialPlatform.FACEBOOK, "engagement",
                               budget_usd=200, effort_level="medium", expected_impact="high",
                               kpis=["aov", "upsell_take_rate"]),
                        Tactic("Loyalty Program", "Points, tiers, referrals",
                               CampaignType.REFERRAL, SocialPlatform.FACEBOOK, "retention",
                               budget_usd=500, effort_level="medium", expected_impact="medium",
                               kpis=["repeat_rate", "referral_revenue"]),
                    ],
                    entry_criteria={"monthly_orders": 500, "roas": ">2.5"},
                    exit_criteria={"monthly_revenue": 100000, "repeat_rate": ">30%"},
                ),
                StrategyPhase(
                    name="Omnichannel & Brand",
                    description="Wholesale, retail, international, brand building",
                    order=3,
                    duration_weeks=16,
                    tactics=[
                        Tactic("TikTok Shop / Instagram Shop", "Native social commerce",
                               CampaignType.PAID_SOCIAL, SocialPlatform.TIKTOK, "conversions",
                               budget_usd=5000, effort_level="medium", expected_impact="high",
                               kpis=["shop_revenue", "conversion_rate"]),
                        Tactic("Amazon Expansion", "FBA + Brand Registry + Ads",
                               CampaignType.PAID_SOCIAL, SocialPlatform.TWITTER, "conversions",
                               budget_usd=5000, effort_level="high", expected_impact="high",
                               kpis=["amazon_revenue", "organic_rank"]),
                        Tactic("PR & Brand Partnerships", "Media features, collabs",
                               CampaignType.PR, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=3000, effort_level="high", expected_impact="medium",
                               kpis=["press_mentions", "brand_search_volume"]),
                        Tactic("International Expansion", "Localized stores, shipping",
                               CampaignType.CONTENT, SocialPlatform.FACEBOOK, "traffic",
                               budget_usd=10000, effort_level="high", expected_impact="high",
                               kpis=["intl_revenue_pct", "intl_cac"]),
                    ],
                    entry_criteria={"annual_revenue": 1000000},
                    exit_criteria={"annual_revenue": 10000000},
                ),
            ],
            benchmarks={
                "average_cpa": 15.0,
                "target_roas": 3.0,
                "email_capture_rate": 0.15,
                "repeat_purchase_rate": 0.3,
                "average_order_value": 75.0,
                "conversion_rate": 0.025,
                "cart_abandonment_rate": 0.7,
            },
            recommended_stack={
                "platform": "Shopify / WooCommerce / Medusa",
                "payments": "Stripe / Shopify Payments",
                "email_sms": "Klaviyo / Postscript / Attentive",
                "ads": "Meta Ads Manager / Google Ads / TikTok Ads",
                "analytics": "Triple Whale / Northbeam / GA4",
                "reviews": "Okendo / Junip / Loox",
                "subscription": "Recharge / Bold / Stay.ai",
                "fulfillment": "ShipStation / ShipBob / Deliverr",
            },
            key_metrics=["Revenue", "ROAS", "CAC", "LTV", "Repeat Rate", "AOV", "Conversion Rate"],
            common_pitfalls=[
                "Relying on single channel",
                "Ignoring retention",
                "Bad unit economics",
                "No creative testing system",
                "Inventory mismanagement",
            ],
        )
    
    def _build_mobile_app_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.MOBILE_APP,
            name="Mobile App Growth Playbook (iOS/Android)",
            description="App growth: ASO → Paid UA → Retention → LTV optimization",
            phases=[
                StrategyPhase(
                    name="Pre-Launch & ASO Foundation",
                    description="Optimize store listing, build anticipation",
                    order=1,
                    duration_weeks=4,
                    tactics=[
                        Tactic("ASO - Keyword Optimization", "Research & implement high-volume keywords",
                               CampaignType.ASO, SocialPlatform.YOUTUBE, "keyword_rankings",
                               budget_usd=500, effort_level="medium", expected_impact="high",
                               kpis=["keyword_rankings", "impressions"]),
                        Tactic("ASO - Creative Optimization", "A/B test screenshots, video, icon",
                               CampaignType.ASO, SocialPlatform.YOUTUBE, "installs",
                               budget_usd=300, effort_level="medium", expected_impact="high",
                               kpis=["conversion_rate", "install_rate"]),
                        Tactic("Pre-Launch Waitlist", "Landing page + TestFlight/Play Console beta",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "lead_generation",
                               budget_usd=200, effort_level="low", expected_impact="medium",
                               kpis=["waitlist_size", "beta_activation"]),
                        Tactic("Press Kit & Outreach", "TechCrunch, Product Hunt, app review sites",
                               CampaignType.PR, SocialPlatform.TWITTER, "brand_awareness",
                               budget_usd=0, effort_level="high", expected_impact="medium",
                               kpis=["press_mentions", "pre_registrations"]),
                    ],
                    exit_criteria={"pre_registrations": 1000, "aso_score": ">80"},
                ),
                StrategyPhase(
                    name="Launch & Early UA",
                    description="Launch burst, initial paid UA, retention focus",
                    order=2,
                    duration_weeks=6,
                    tactics=[
                        Tactic("Apple Search Ads", "High-intent search campaigns",
                               CampaignType.PAID_SOCIAL, SocialPlatform.YOUTUBE, "app_installs",
                               budget_usd=2000, effort_level="medium", expected_impact="high",
                               kpis=["cpi", "tap_through_rate"]),
                        Tactic("Meta App Install Ads", "Broad + lookalike audiences",
                               CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "app_installs",
                               budget_usd=5000, effort_level="medium", expected_impact="high",
                               kpis=["cpi", "d1_retention", "d7_retention"]),
                        Tactic("TikTok Spark Ads", "UGC-style creative for younger demographics",
                               CampaignType.PAID_SOCIAL, SocialPlatform.TIKTOK, "app_installs",
                               budget_usd=3000, effort_level="medium", expected_impact="high",
                               kpis=["cpi", "d1_retention"]),
                        Tactic("Onboarding Optimization", "Reduce friction, increase activation",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "engagement",
                               budget_usd=1000, effort_level="high", expected_impact="high",
                               kpis=["onboarding_completion", "d1_retention"]),
                        Tactic("Push Notification Strategy", "Permission priming + behavioral triggers",
                               CampaignType.PUSH, SocialPlatform.YOUTUBE, "retention",
                               budget_usd=200, effort_level="low", expected_impact="high",
                               kpis=["push_opt_in", "d7_retention"]),
                    ],
                    entry_criteria={"d1_retention": ">35%"},
                    exit_criteria={"d7_retention": ">15%", "cpi": "<$3"},
                ),
                StrategyPhase(
                    name="Scale UA & Monetization",
                    description="Scale spend, optimize LTV, subscription optimization",
                    order=3,
                    duration_weeks=12,
                    tactics=[
                        Tactic("Google UAC", "Universal App Campaigns across Google properties",
                               CampaignType.PAID_SOCIAL, SocialPlatform.YOUTUBE, "app_installs",
                               budget_usd=10000, effort_level="low", expected_impact="high",
                               kpis=["cpi", "roas_d7", "roas_d30"]),
                        Tactic("IronSource / Unity Ads", "Mediated ad networks for games",
                               CampaignType.PAID_SOCIAL, SocialPlatform.YOUTUBE, "app_installs",
                               budget_usd=5000, effort_level="medium", expected_impact="medium",
                               kpis=["cpi", "arpu"]),
                        Tactic("Subscription Optimization", "Paywall A/B tests, pricing, trials",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "education",
                               budget_usd=2000, effort_level="high", expected_impact="high",
                               kpis=["trial_start_rate", "trial_conversion", "ltv"]),
                        Tactic("Retargeting - Lapsed Users", "Win-back campaigns for churned users",
                               CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "retention",
                               budget_usd=2000, effort_level="medium", expected_impact="medium",
                               kpis=["winback_rate", "reactivated_ltv"]),
                        Tactic("Referral / Invite System", "In-app referrals with rewards",
                               CampaignType.REFERRAL, SocialPlatform.YOUTUBE, "engagement",
                               budget_usd=500, effort_level="medium", expected_impact="high",
                               kpis=["k_factor", "referral_installs"]),
                    ],
                    entry_criteria={"d30_roas": ">0.5", "ltv": ">$10"},
                    exit_criteria={"monthly_active_users": 100000, "ltv_cac": ">3"},
                ),
            ],
            benchmarks={
                "d1_retention": 0.35,
                "d7_retention": 0.15,
                "d30_retention": 0.05,
                "average_cpi": 2.5,
                "trial_conversion_rate": 0.15,
                "subscription_ltv": 50.0,
                "k_factor": 0.2,
            },
            recommended_stack={
                "analytics": "Amplitude / Mixpanel / Firebase",
                "attribution": "AppsFlyer / Adjust / Branch",
                "push": "OneSignal / Braze / Airship",
                "paywall": "RevenueCat / Adapty / Nami",
                "ab_testing": "Firebase Remote Config / LaunchDarkly",
                "crash_reporting": "Sentry / Firebase Crashlytics",
                "aso": "AppTweak / Sensor Tower / data.ai",
            },
            key_metrics=["DAU/MAU", "D1/D7/D30 Retention", "CPI", "LTV", "ARPU", "ROAS D7/D30", "K-factor"],
            common_pitfalls=[
                "Launching without ASO",
                "Ignoring retention for UA",
                "No attribution setup",
                "Single paywall price",
                "Not testing onboarding",
            ],
        )
    
    def _build_content_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.CONTENT,
            name="Content Creator Growth Playbook",
            description="Audience building: Platform diversification → Monetization → Business",
            phases=[
                StrategyPhase(
                    name="Platform Foundation",
                    description="Pick primary platform, define niche, content system",
                    order=1,
                    duration_weeks=4,
                    tactics=[
                        Tactic("YouTube Long-form", "Weekly deep-dive videos, SEO-optimized",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "brand_awareness",
                               budget_usd=500, effort_level="high", expected_impact="high",
                               kpis=["subscribers", "views", "watch_time"]),
                        Tactic("Shorts/Reels/TikTok", "Daily clips from long-form + native",
                               CampaignType.ORGANIC_SOCIAL, SocialPlatform.TIKTOK, "brand_awareness",
                               budget_usd=0, effort_level="medium", expected_impact="high",
                               kpis=["followers", "viral_videos"]),
                        Tactic("Newsletter Launch", "Weekly newsletter, lead magnet",
                               CampaignType.EMAIL, SocialPlatform.LINKEDIN, "conversions",
                               budget_usd=100, effort_level="low", expected_impact="high",
                               kpis=["subscribers", "open_rate"]),
                        Tactic("Twitter/X Threads", "Daily threads, engagement farming",
                               CampaignType.ORGANIC_SOCIAL, SocialPlatform.TWITTER, "engagement",
                               budget_usd=0, effort_level="medium", expected_impact="medium",
                               kpis=["followers", "impressions"]),
                    ],
                    exit_criteria={"total_followers": 10000, "newsletter_subs": 1000},
                ),
                StrategyPhase(
                    name="Audience Growth & Engagement",
                    description="Cross-platform repurposing, community building",
                    order=2,
                    duration_weeks=8,
                    tactics=[
                        Tactic("Content Repurposing System", "1 video → 10+ pieces across platforms",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "brand_awareness",
                               budget_usd=300, effort_level="medium", expected_impact="high",
                               kpis=["output_volume", "cross_platform_reach"]),
                        Tactic("Community Platform", "Discord/Skool/Circle for super fans",
                               CampaignType.COMMUNITY, SocialPlatform.DISCORD, "engagement",
                               budget_usd=200, effort_level="medium", expected_impact="high",
                               kpis=["community_members", "active_rate"]),
                        Tactic("Collaborations", "Guest appearances, cross-pollination",
                               CampaignType.PARTNERSHIP, SocialPlatform.YOUTUBE, "brand_awareness",
                               budget_usd=0, effort_level="high", expected_impact="high",
                               kpis=["collab_views", "new_subscribers"]),
                        Tactic("SEO Content", "Blog posts for search traffic",
                               CampaignType.SEO, SocialPlatform.LINKEDIN, "organic_traffic",
                               budget_usd=500, effort_level="high", expected_impact="medium",
                               kpis=["organic_traffic", "keyword_rankings"]),
                    ],
                    entry_criteria={"newsletter_subs": 5000},
                    exit_criteria={"newsletter_subs": 25000, "total_followers": 100000},
                ),
                StrategyPhase(
                    name="Monetization & Business",
                    description="Products, sponsorships, courses, membership",
                    order=3,
                    duration_weeks=12,
                    tactics=[
                        Tactic("Digital Products", "Templates, courses, cohorts",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "education",
                               budget_usd=2000, effort_level="high", expected_impact="high",
                               kpis=["product_revenue", "conversion_rate"]),
                        Tactic("Sponsorship Sales", "Media kit, outreach, packages",
                               CampaignType.PR, SocialPlatform.LINKEDIN, "reach",
                               budget_usd=500, effort_level="high", expected_impact="high",
                               kpis=["sponsorship_revenue", "fill_rate"]),
                        Tactic("Paid Membership", "Patreon/Memberful/Substack paid tier",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "lead_generation",
                               budget_usd=200, effort_level="medium", expected_impact="medium",
                               kpis=["paid_members", "mrr"]),
                        Tactic("Affiliate Marketing", "Curated tool recommendations",
                               CampaignType.REFERRAL, SocialPlatform.YOUTUBE, "conversions",
                               budget_usd=0, effort_level="low", expected_impact="medium",
                               kpis=["affiliate_revenue", "click_through_rate"]),
                    ],
                    entry_criteria={"newsletter_subs": 50000},
                    exit_criteria={"monthly_revenue": 50000},
                ),
            ],
            benchmarks={
                "newsletter_open_rate": 0.35,
                "newsletter_ctr": 0.03,
                "youtube_ctr": 0.05,
                "sponsorship_cpm": 25.0,
                "course_conversion_rate": 0.02,
                "paid_member_conversion": 0.01,
            },
            recommended_stack={
                "video_editing": "DaVinci Resolve / Premiere / CapCut",
                "thumbnail": "Canva / Photoshop / Figma",
                "scheduling": "Buffer / Later / Metricool / Typefully",
                "analytics": "TubeBuddy / VidIQ / Social Blade",
                "newsletter": "Beehiiv / ConvertKit / Substack",
                "community": "Discord / Skool / Circle / Geneva",
                "payments": "Stripe / Gumroad / Lemon Squeezy",
            },
            key_metrics=["Total Audience", "Newsletter Subscribers", "Revenue", "Engagement Rate", "Content Output"],
            common_pitfalls=[
                "Too many platforms at once",
                "Inconsistent posting",
                "No email list ownership",
                "Monetizing too early",
                "Burnout from volume",
            ],
        )
    
    # ... (additional niche strategies would follow the same pattern)
    # For brevity, I'll create abbreviated versions for remaining niches
    
    def _build_fintech_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.FINTECH, "FinTech Growth Playbook",
            "Compliance-first growth: Trust → Security → Scale",
            benchmarks={"cac": 200, "ltv": 2000, "kyc_conversion": 0.6, "fraud_rate": 0.001},
            key_metrics=["Users", "AUM", "Transaction Volume", "Compliance Score", "Fraud Rate"])
    
    def _build_healthtech_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.HEALTHTECH, "HealthTech Growth Playbook",
            "HIPAA-compliant growth: Clinical validation → Provider adoption → Patient acquisition",
            benchmarks={"cac": 500, "ltv": 5000, "provider_adoption": 0.1, "patient_retention": 0.7},
            key_metrics=["Patients", "Providers", "Appointments", "Compliance", "NPS"])
    
    def _build_edtech_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.EDTECH, "EdTech Growth Playbook",
            "Learning outcomes first: Content quality → Completion rates → Certifications → B2B",
            benchmarks={"course_completion": 0.15, "certification_rate": 0.05, "b2b_contract_value": 50000},
            key_metrics=["Learners", "Completion Rate", "Certifications", "B2B Revenue", "NPS"])
    
    def _build_marketplace_strategy(self) -> NicheStrategy:
        return NicheStrategy(
                id=str(uuid.uuid4()),
                niche_type=NicheType.MARKETPLACE,
                name="Marketplace Growth Playbook",
                description="Liquidity first: Supply constraint → Demand generation → Network effects → Trust",
                phases=[
                    StrategyPhase(
                        name="Supply Acquisition",
                        description="Onboard initial supply side, build inventory",
                        order=1,
                        duration_weeks=6,
                        tactics=[
                            Tactic("Supply Side Outreach", "Direct sales to initial providers/sellers",
                                   CampaignType.OUTREACH, SocialPlatform.LINKEDIN, "lead_generation",
                                   budget_usd=2000, effort_level="high", expected_impact="high",
                                   kpis=["supply_signed", "inventory_count"]),
                            Tactic("Provider Content", "Case studies, success stories for supply side",
                                   CampaignType.CONTENT, SocialPlatform.LINKEDIN, "brand_awareness",
                                   budget_usd=1000, effort_level="medium", expected_impact="medium",
                                   kpis=["provider_leads", "content_engagement"]),
                            Tactic("SEO for Supply Keywords", "Rank for 'sell on X', 'list on X'",
                                   CampaignType.SEO, SocialPlatform.LINKEDIN, "organic_traffic",
                                   budget_usd=500, effort_level="high", expected_impact="high",
                                   kpis=["organic_supply_leads", "keyword_rankings"]),
                        ],
                        exit_criteria={"active_supply": 100, "inventory_depth": 500},
                    ),
                    StrategyPhase(
                        name="Demand Generation",
                        description="Acquire buyers, validate product-market fit",
                        order=2,
                        duration_weeks=8,
                        tactics=[
                            Tactic("Paid Search - High Intent", "Google Ads for transactional keywords",
                                   CampaignType.PAID_SEARCH, SocialPlatform.FACEBOOK, "conversions",
                                   budget_usd=5000, effort_level="medium", expected_impact="high",
                                   kpis=["cpa", "roas", "buyer_signups"]),
                            Tactic("Paid Social - Lookalike", "Meta lookalike from early buyers",
                                   CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "conversions",
                                   budget_usd=3000, effort_level="medium", expected_impact="high",
                                   kpis=["cpa", "buyer_signups"]),
                            Tactic("Marketplace SEO", "Category pages, listing pages, programmatic SEO",
                                   CampaignType.SEO, SocialPlatform.FACEBOOK, "organic_traffic",
                                   budget_usd=2000, effort_level="high", expected_impact="high",
                                   kpis=["organic_traffic", "search_impressions"]),
                            Tactic("Referral Program", "Double-sided referral incentives",
                                   CampaignType.REFERRAL, SocialPlatform.FACEBOOK, "engagement",
                                   budget_usd=1000, effort_level="medium", expected_impact="high",
                                   kpis=["k_factor", "referral_gmv"]),
                        ],
                        entry_criteria={"active_supply": 50},
                        exit_criteria={"monthly_buyers": 1000, "gmv_monthly": 10000},
                    ),
                    StrategyPhase(
                        name="Liquidity & Network Effects",
                        description="Balance supply/demand, build trust, retention",
                        order=3,
                        duration_weeks=12,
                        tactics=[
                            Tactic("Email Retention", "Buyer & seller lifecycle emails",
                                   CampaignType.EMAIL, SocialPlatform.LINKEDIN, "retention",
                                   budget_usd=500, effort_level="low", expected_impact="high",
                                   kpis=["repeat_rate", "lifecycle_revenue"]),
                            Tactic("Trust Signals", "Reviews, verification, guarantees content",
                                   CampaignType.CONTENT, SocialPlatform.LINKEDIN, "brand_awareness",
                                   budget_usd=1000, effort_level="medium", expected_impact="medium",
                                   kpis=["trust_score", "conversion_rate"]),
                            Tactic("Community Building", "Seller forums, buyer communities",
                                   CampaignType.CONTENT, SocialPlatform.LINKEDIN, "engagement",
                                   budget_usd=1000, effort_level="medium", expected_impact="medium",
                                   kpis=["community_members", "active_rate"]),
                            Tactic("PR & Partnerships", "Industry partnerships, press coverage",
                                   CampaignType.PR, SocialPlatform.LINKEDIN, "reach",
                                   budget_usd=2000, effort_level="high", expected_impact="high",
                                   kpis=["press_mentions", "partner_gmv"]),
                        ],
                        entry_criteria={"gmv_monthly": 5000},
                        exit_criteria={"liquidity_ratio": 0.3, "repeat_buyer_rate": 0.4},
                    ),
                ],
                benchmarks={
                    "take_rate": 0.15,
                    "liquidity_ratio": 0.3,
                    "repeat_buyer_rate": 0.4,
                    "supply_demand_ratio": 1.5,
                    "buyer_cac": 50,
                },
                recommended_stack={
                    "marketplace_saas": "Sharetribe / Arcadier / Custom",
                    "payments": "Stripe Connect / Mangopay / Adyen",
                    "search": "Algolia / Meilisearch / Elasticsearch",
                    "analytics": "Mixpanel / Amplitude / PostHog",
                    "email": "SendGrid / Postmark / Resend",
                    "trust": "Stripe Identity / Persona / Veriff",
                },
                key_metrics=["GMV", "Take Rate", "Liquidity", "Supply/Demand Ratio", "Repeat Rate", "Buyer CAC", "Seller LTV"],
                common_pitfalls=[
                    "Launching without critical mass of supply",
                    "Ignoring trust/safety until too late",
                    "Not measuring liquidity early",
                    "Single-sided focus (only buyers or only sellers)",
                    "Premature scaling before PMF",
                ],
            )

    def _build_ai_ml_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.AI_ML,
            name="AI/ML Product Growth Playbook",
            description="Demo-driven: Technical credibility → Developer adoption → Enterprise sales",
            phases=[
                StrategyPhase(
                    name="Technical Credibility",
                    description="Build technical authority, showcase capabilities",
                    order=1,
                    duration_weeks=6,
                    tactics=[
                        Tactic("Technical Blog Posts", "Deep-dive posts on model architecture, benchmarks",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=1000, effort_level="high", expected_impact="high",
                               kpis=["blog_traffic", "technical_signups"]),
                        Tactic("Open Source Release", "Release model weights, SDK, or demo repo",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "brand_awareness",
                               budget_usd=500, effort_level="high", expected_impact="high",
                               kpis=["github_stars", "forks", "downloads"]),
                        Tactic("Hugging Face / Model Hub", "Publish model to HF with demo space",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=200, effort_level="medium", expected_impact="high",
                               kpis=["model_downloads", "space_visits"]),
                        Tactic("Conference Talks", "Submit to NeurIPS, ICML, AI Engineer Summit",
                               CampaignType.PR, SocialPlatform.LINKEDIN, "reach",
                               budget_usd=2000, effort_level="high", expected_impact="medium",
                               kpis=["talk_acceptances", "attendee_leads"]),
                    ],
                    exit_criteria={"github_stars": 500, "technical_signups": 100},
                ),
                StrategyPhase(
                    name="Developer Adoption",
                    description="Get developers using the API, build community",
                    order=2,
                    duration_weeks=10,
                    tactics=[
                        Tactic("Developer Docs & Tutorials", "Interactive docs, notebooks, quickstarts",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "education",
                               budget_usd=2000, effort_level="high", expected_impact="high",
                               kpis=["doc_views", "tutorial_completions"]),
                        Tactic("Free Tier + API Keys", "Generous free tier, self-serve signup",
                               CampaignType.PAID_SEARCH, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=3000, effort_level="medium", expected_impact="high",
                               kpis=["developer_signups", "api_calls_day"]),
                        Tactic("Discord/Slack Community", "Technical community, support, feedback",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "engagement",
                               budget_usd=500, effort_level="medium", expected_impact="high",
                               kpis=["community_members", "active_developers"]),
                        Tactic("Hackathons & Bounties", "Sponsor events, offer prizes for builds",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "engagement",
                               budget_usd=5000, effort_level="high", expected_impact="medium",
                               kpis=["hackathon_projects", "bounty_completions"]),
                        Tactic("YouTube Technical Content", "Architecture deep-dives, live coding",
                               CampaignType.CONTENT, SocialPlatform.YOUTUBE, "education",
                               budget_usd=1000, effort_level="high", expected_impact="medium",
                               kpis=["subscribers", "views", "github_clicks"]),
                    ],
                    entry_criteria={"github_stars": 500},
                    exit_criteria={"developer_signups": 1000, "api_calls_day": 10000},
                ),
                StrategyPhase(
                    name="Enterprise Sales",
                    description="Convert developers to enterprise deals",
                    order=3,
                    duration_weeks=16,
                    tactics=[
                        Tactic("Enterprise Landing Pages", "Security, compliance, SLA, case studies",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "lead_generation",
                               budget_usd=2000, effort_level="high", expected_impact="high",
                               kpis=["enterprise_leads", "demo_requests"]),
                        Tactic("Outbound to ML Teams", "Target ML engineers at target companies",
                               CampaignType.OUTREACH, SocialPlatform.LINKEDIN, "lead_generation",
                               budget_usd=5000, effort_level="high", expected_impact="high",
                               kpis=["meetings_booked", "pipeline_value"]),
                        Tactic("Pilot Programs", "Paid pilots with design partners",
                               CampaignType.PARTNERSHIP, SocialPlatform.LINKEDIN, "conversions",
                               budget_usd=10000, effort_level="high", expected_impact="high",
                               kpis=["pilot_signups", "pilot_to_paid"]),
                        Tactic("ROI Calculators", "Interactive tools showing cost savings",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "education",
                               budget_usd=1000, effort_level="medium", expected_impact="medium",
                               kpis=["calculator_completions", "qualified_leads"]),
                    ],
                    entry_criteria={"developer_signups": 500, "api_calls_day": 1000},
                    exit_criteria={"enterprise_deals": 5, "enterprise_arr": 100000},
                ),
            ],
            benchmarks={
                "developer_signups": 1000,
                "api_calls_day": 100000,
                "enterprise_deals": 5,
                "github_stars": 5000,
                "community_members": 2000,
            },
            recommended_stack={
                "model_serving": "vLLM / TGI / TensorRT-LLM / Modal / Replicate",
                "api_gateway": "FastAPI / Kong / AWS API Gateway",
                "monitoring": "Langfuse / Helicone / LangSmith / Prometheus",
                "auth_billing": "Stripe / Paddle / Lago / Custom",
                "docs": "Mintlify / Redocly / Docusaurus",
                "community": "Discord / Slack / GitHub Discussions",
                "ci_cd": "GitHub Actions / GitLab CI / Modal",
            },
            key_metrics=["Developers", "API Usage", "Enterprise ARR", "Model Accuracy", "Latency", "GitHub Stars", "Community Size"],
            common_pitfalls=[
                "No free tier or too restrictive",
                "Poor documentation/DX",
                "Ignoring open source community",
                "Selling to enterprises before developer adoption",
                "No observability/debugging for users",
                "Overpromising on accuracy/latency",
            ],
        )

    def _build_gaming_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.GAMING,
            name="Gaming Growth Playbook",
            description="Fun first: Core loop → Retention → Monetization → LiveOps → Community",
            phases=[
                StrategyPhase(
                    name="Core Loop & Retention",
                    description="Validate core gameplay, optimize early retention",
                    order=1,
                    duration_weeks=8,
                    tactics=[
                        Tactic("Playtesting & Iteration", "Internal + external playtests, metrics-driven iteration",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "education",
                               budget_usd=2000, effort_level="high", expected_impact="high",
                               kpis=["d1_retention", "d7_retention", "session_length"]),
                        Tactic("Dev Logs / Behind-the-scenes", "Build in public, technical dev logs",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "brand_awareness",
                               budget_usd=500, effort_level="medium", expected_impact="medium",
                               kpis=["followers", "wishlists"]),
                        Tactic("Steam Page Optimization", "Capsule, trailer, tags, description A/B testing",
                               CampaignType.CONTENT, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=500, effort_level="medium", expected_impact="high",
                               kpis=["page_visits", "wishlist_conversion"]),
                        Tactic("Discord Community", "Early access, feedback loop, moderation",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "engagement",
                               budget_usd=200, effort_level="medium", expected_impact="high",
                               kpis=["discord_members", "active_players"]),
                    ],
                    exit_criteria={"d1_retention": 0.35, "d7_retention": 0.15, "wishlists": 5000},
                ),
                StrategyPhase(
                    name="Launch & User Acquisition",
                    description="Release, paid UA, influencer marketing",
                    order=2,
                    duration_weeks=6,
                    tactics=[
                        Tactic("Influencer / Streamer Program", "Sponsored streams, key giveaways, affiliate",
                               CampaignType.PARTNERSHIP, SocialPlatform.YOUTUBE, "conversions",
                               budget_usd=10000, effort_level="high", expected_impact="high",
                               kpis=["concurrent_viewers", "installs", "cpi"]),
                        Tactic("Paid User Acquisition", "Meta, TikTok, Google UAC, creative testing",
                               CampaignType.PAID_SOCIAL, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=20000, effort_level="high", expected_impact="high",
                               kpis=["cpi", "roas_d7", "roas_d30"]),
                        Tactic("Press & Reviews", "Review keys, embargo, Metacritic optimization",
                               CampaignType.PR, SocialPlatform.TWITTER, "reach",
                               budget_usd=2000, effort_level="high", expected_impact="medium",
                               kpis=["review_score", "press_mentions"]),
                        Tactic("Launch Events / Tournaments", "Launch tournament, community events",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "engagement",
                               budget_usd=3000, effort_level="medium", expected_impact="medium",
                               kpis=["participants", "peak_ccu"]),
                    ],
                    entry_criteria={"d1_retention": 0.3, "wishlists": 3000},
                    exit_criteria={"dau": 10000, "d1_retention": 0.4},
                ),
                StrategyPhase(
                    name="LiveOps & Monetization",
                    description="Events, battle pass, IAP optimization, seasonal content",
                    order=3,
                    duration_weeks=52,
                    tactics=[
                        Tactic("LiveOps Calendar", "Monthly events, limited-time modes, seasonal content",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "retention",
                               budget_usd=5000, effort_level="high", expected_impact="high",
                               kpis=["event_participation", "retention_lift"]),
                        Tactic("Battle Pass / Season Pass", "Cosmetic progression, FOMO, whale retention",
                               CampaignType.CONTENT, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=2000, effort_level="high", expected_impact="high",
                               kpis=["pass_purchase_rate", "arpdau"]),
                        Tactic("IAP Optimization", "Price testing, bundles, first-purchase offers",
                               CampaignType.CONTENT, SocialPlatform.FACEBOOK, "conversions",
                               budget_usd=1000, effort_level="medium", expected_impact="high",
                               kpis=["payer_rate", "arpdau", "ltv"]),
                        Tactic("Community Content / UGC", "Mod support, map editor, creator program",
                               CampaignType.PARTNERSHIP, SocialPlatform.YOUTUBE, "engagement",
                               budget_usd=3000, effort_level="high", expected_impact="medium",
                               kpis=["ugc_submissions", "creator_revenue_share"]),
                    ],
                    entry_criteria={"dau": 5000, "payer_rate": 0.01},
                    exit_criteria={"arpdau": 0.1, "payer_rate": 0.02, "d30_retention": 0.1},
                ),
            ],
            benchmarks={
                "d1_retention": 0.4,
                "d7_retention": 0.15,
                "d30_retention": 0.1,
                "arpdau": 0.1,
                "payer_rate": 0.02,
                "k_factor": 0.1,
            },
            recommended_stack={
                "analytics": "GameAnalytics / Unity Analytics / Custom",
                "attribution": "AppsFlyer / Adjust / Singular",
                "liveops": "PlayFab / GameSparks / Custom",
                "community": "Discord / Guilded / Steam",
                "crash_reporting": "Sentry / Firebase Crashlytics",
                "ab_testing": "Remote Config / Custom",
            },
            key_metrics=["DAU", "Retention (D1/D7/D30)", "ARPDAU", "Payer Rate", "LTV", "Session Length", "CPI", "ROAS"],
            common_pitfalls=[
                "Launching with poor D1 retention",
                "No liveops pipeline ready at launch",
                "Ignoring community feedback",
                "Over-monetizing early (killing retention)",
                "No creative testing pipeline for UA",
                "Single-platform dependency",
            ],
        )

    def _build_crypto_strategy(self) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=NicheType.CRYPTO,
            name="Crypto/Web3 Growth Playbook",
            description="Community-first: Tokenomics → Community → Liquidity → Utility → Governance",
            phases=[
                StrategyPhase(
                    name="Foundation & Tokenomics",
                    description="Design sustainable tokenomics, legal compliance, tech audit",
                    order=1,
                    duration_weeks=8,
                    tactics=[
                        Tactic("Tokenomics Design", "Supply, distribution, vesting, utility, burn mechanisms",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "education",
                               budget_usd=10000, effort_level="high", expected_impact="high",
                               kpis=["tokenomics_score", "legal_approval"]),
                        Tactic("Technical Audit", "Smart contract audit, formal verification",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=25000, effort_level="high", expected_impact="high",
                               kpis=["audit_passed", "vulnerabilities_fixed"]),
                        Tactic("Whitepaper & Litepaper", "Technical vision, token utility, roadmap",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "education",
                               budget_usd=2000, effort_level="high", expected_impact="medium",
                               kpis=["whitepaper_downloads", "technical_signups"]),
                        Tactic("Legal & Compliance", "Jurisdiction selection, KYC/AML, regulatory review",
                               CampaignType.CONTENT, SocialPlatform.LINKEDIN, "brand_awareness",
                               budget_usd=15000, effort_level="high", expected_impact="high",
                               kpis=["legal_opinion", "compliance_checklist"]),
                    ],
                    exit_criteria={"audit_passed": True, "legal_clear": True, "whitepaper_done": True},
                ),
                StrategyPhase(
                    name="Community Building",
                    description="Build core community, ambassadors, early adopters",
                    order=2,
                    duration_weeks=12,
                    tactics=[
                        Tactic("Discord/Telegram Setup", "Roles, verification, gated channels, moderation",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "engagement",
                               budget_usd=1000, effort_level="medium", expected_impact="high",
                               kpis=["members", "active_rate", "message_volume"]),
                        Tactic("Ambassador Program", "Recruit, incentivize, track KOLs and micro-influencers",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "reach",
                               budget_usd=5000, effort_level="high", expected_impact="high",
                               kpis=["ambassadors", "referral_signups", "content_pieces"]),
                        Tactic("Zealy/Galxe Quests", "On-chain/off-chain quests, rewards, leaderboards",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "engagement",
                               budget_usd=3000, effort_level="medium", expected_impact="high",
                               kpis=["quest_completions", "unique_participants"]),
                        Tactic("Twitter/X Presence", "Daily threads, spaces, memes, technical content",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "brand_awareness",
                               budget_usd=1000, effort_level="high", expected_impact="high",
                               kpis=["followers", "impressions", "engagement_rate"]),
                    ],
                    entry_criteria={"audit_passed": True},
                    exit_criteria={"community_members": 10000, "active_rate": 0.1, "twitter_followers": 5000},
                ),
                StrategyPhase(
                    name="Launch & Liquidity",
                    description="TGE, liquidity bootstrapping, market making, exchange listings",
                    order=3,
                    duration_weeks=8,
                    tactics=[
                        Tactic("IDO / TGE Execution", "Launchpad selection, whitelist, vesting config",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "conversions",
                               budget_usd=50000, effort_level="high", expected_impact="high",
                               kpis=["raise_amount", "participants", "oversubscription"]),
                        Tactic("Liquidity Bootstrapping", "Initial LP, concentrated liquidity, incentives",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "conversions",
                               budget_usd=100000, effort_level="high", expected_impact="high",
                               kpis=["tvl", "liquidity_depth", "slippage"]),
                        Tactic("Market Making", "Professional MM, spread management, cross-exchange",
                               CampaignType.PARTNERSHIP, SocialPlatform.LINKEDIN, "conversions",
                               budget_usd=20000, effort_level="high", expected_impact="high",
                               kpis=["spread", "uptime", "volume"]),
                        Tactic("CEX Listings", "Tier 1/2 exchange applications, market making reqs",
                               CampaignType.PARTNERSHIP, SocialPlatform.LINKEDIN, "reach",
                               budget_usd=50000, effort_level="high", expected_impact="high",
                               kpis=["exchanges_listed", "volume_24h"]),
                    ],
                    entry_criteria={"community_members": 5000, "audit_passed": True},
                    exit_criteria={"tvl": 1000000, "holders": 5000, "exchanges": 3},
                ),
                StrategyPhase(
                    name="Utility & Governance",
                    description="Product launch, real utility, DAO transition, sustainable growth",
                    order=4,
                    duration_weeks=52,
                    tactics=[
                        Tactic("Product Mainnet Launch", "DApp release, core features, user onboarding",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "conversions",
                               budget_usd=10000, effort_level="high", expected_impact="high",
                               kpis=["dau", "transactions_day", "unique_users"]),
                        Tactic("Staking / Yield Programs", "Single-sided staking, LP rewards, gauge voting",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "retention",
                               budget_usd=50000, effort_level="high", expected_impact="high",
                               kpis=["staked_percent", "apy", "staker_count"]),
                        Tactic("Governance Activation", "Proposal process, voting, treasury management",
                               CampaignType.CONTENT, SocialPlatform.TWITTER, "engagement",
                               budget_usd=5000, effort_level="medium", expected_impact="medium",
                               kpis=["proposals", "voter_participation", "treasury_growth"]),
                        Tactic("Ecosystem Grants / Hackathons", "Developer grants, hackathons, bounties",
                               CampaignType.PARTNERSHIP, SocialPlatform.TWITTER, "reach",
                               budget_usd=100000, effort_level="high", expected_impact="high",
                               kpis=["grants_awarded", "projects_launched", "devs_onboarded"]),
                    ],
                    entry_criteria={"product_ready": True, "tvl": 500000},
                    exit_criteria={"dau": 10000, "governance_participation": 0.1, "ecosystem_projects": 20},
                ),
            ],
            benchmarks={
                "token_holders": 10000,
                "tvl": 1000000,
                "dau_mau": 0.3,
                "governance_participation": 0.1,
                "ecosystem_projects": 20,
            },
            recommended_stack={
                "smart_contracts": "Solidity / Rust (Solana) / Vyper / Cairo",
                "frontend": "React / Next.js / RainbowKit / Wagmi / Viem",
                "indexing": "The Graph / Subsquid / Goldsky / Ponder",
                "analytics": "Dune / Nansen / Arkham / Custom",
                "community": "Discord / Telegram / Guild.xyz / Snapshot",
                "questing": "Zealy / Galxe / Layer3 / QuestN",
                "wallets": "MetaMask / Rainbow / WalletConnect / Privy",
            },
            key_metrics=["TVL", "Token Holders", "Daily Active Wallets", "Transaction Volume", "Governance Participation", "Ecosystem Projects"],
            common_pitfalls=[
                "Unsustainable tokenomics (high inflation, no utility)",
                "Launching token before product",
                "Ignoring regulatory/compliance",
                "Mercenary community (only farming incentives)",
                "Poor security (unaudited contracts, no bug bounty)",
                "Over-reliance on CEX listings for liquidity",
                "No clear path to protocol revenue",
            ],
        )

    def _build_devtools_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.DEVTOOLS, "DevTools Growth Playbook",
            "Developer love: DX → Open source → Community → Enterprise → Platform",
            benchmarks={"github_stars": 5000, "npm_downloads": 100000, "enterprise_leads": 50},
            key_metrics=["Stars", "Downloads", "Contributors", "Enterprise ARR", "NPS"])
    
    def _build_productivity_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.PRODUCTIVITY, "Productivity App Growth Playbook",
            "Workflow integration: Single-player → Multiplayer → Team → Enterprise",
            benchmarks={"dau_mau": 0.4, "team_conversion": 0.1, "seat_expansion": 2.5},
            key_metrics=["MAU", "DAU/MAU", "Teams", "Seats/Team", "Net Revenue Retention"])
    
    def _build_social_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.SOCIAL, "Social App Growth Playbook",
            "Network effects: Atomic network → Density → Scale → Monetization",
            benchmarks={"dau_mau": 0.5, "invites_sent": 3, "viral_coefficient": 0.3},
            key_metrics=["MAU", "DAU/MAU", "Invites Sent", "K-factor", "Session Time", "Retention"])
    
    def _build_travel_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.TRAVEL, "Travel Tech Growth Playbook",
            "Seasonal & Trust: SEO → Reviews → Partnerships → Loyalty → Marketplace",
            benchmarks={"booking_conversion": 0.03, "repeat_bookings": 0.2, "review_rate": 0.15},
            key_metrics=["Bookings", "GMV", "Conversion Rate", "Reviews", "Repeat Rate"])
    
    def _build_real_estate_strategy(self) -> NicheStrategy:
        return self._build_generic_strategy(NicheType.REAL_ESTATE, "PropTech Growth Playbook",
            "High-value transactions: Lead gen → CRM → Transaction coordination → Marketplace",
            benchmarks={"lead_to_close": 0.05, "avg_commission": 10000, "referral_rate": 0.3},
            key_metrics=["Leads", "Transactions", "GMV", "Commission Revenue", "Agent Count"])
    
    def _build_generic_strategy(
        self,
        niche_type: NicheType,
        name: str = "",
        description: str = "",
        benchmarks: Dict = None,
        key_metrics: List = None,
    ) -> NicheStrategy:
        return NicheStrategy(
            id=str(uuid.uuid4()),
            niche_type=niche_type,
            name=name or f"{niche_type.value.title()} Growth Playbook",
            description=description or f"Growth strategy for {niche_type.value}",
            phases=[],
            benchmarks=benchmarks or {},
            recommended_stack={},
            key_metrics=key_metrics or [],
            common_pitfalls=[],
        )
    
    def _save_strategy(self, strategy: NicheStrategy):
        with self.db.transaction() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO niche_strategies (
                    id, niche_type, name, description, phases, benchmarks,
                    recommended_stack, key_metrics, common_pitfalls, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                strategy.id, strategy.niche_type.value, strategy.name, strategy.description,
                json.dumps([{
                    "name": p.name, "description": p.description, "order": p.order,
                    "duration_weeks": p.duration_weeks,
                    "tactics": [t.__dict__ for t in p.tactics],
                    "entry_criteria": p.entry_criteria,
                    "exit_criteria": p.exit_criteria,
                } for p in strategy.phases]),
                json.dumps(strategy.benchmarks),
                json.dumps(strategy.recommended_stack),
                json.dumps(strategy.key_metrics),
                json.dumps(strategy.common_pitfalls),
                strategy.created_at, strategy.updated_at,
            ))
    
    def get_strategy(self, strategy_id: str) -> Optional[NicheStrategy]:
        """Get a strategy by ID."""
        row = self.db.fetchone("SELECT * FROM niche_strategies WHERE id = ?", (strategy_id,))
        if not row:
            return None
        return self._row_to_strategy(row)
    
    def get_strategy_by_niche(self, niche_type: Union[NicheType, str]) -> Optional[NicheStrategy]:
        """Get strategy by niche type from DB."""
        if isinstance(niche_type, str):
            niche_type = NicheType(niche_type)
        if niche_type in self._strategies:
            return self._strategies[niche_type]

        row = self.db.fetchone(
            "SELECT * FROM niche_strategies WHERE niche_type = ? ORDER BY created_at DESC LIMIT 1",
            (niche_type.value,)
        )
        if row:
            return self._row_to_strategy(row)
        return None
    
    def get_or_create_strategy(self, niche_type: NicheType) -> NicheStrategy:
        """Get existing strategy or return built-in."""
        return self.get_strategy_by_niche(niche_type) or self._strategies.get(niche_type)
    
    def list_strategies(self, niche_type: Optional[NicheType] = None) -> List[NicheStrategy]:
        """List all strategies."""
        query = "SELECT * FROM niche_strategies WHERE 1=1"
        params = []
        if niche_type:
            query += " AND niche_type = ?"
            params.append(niche_type.value)
        query += " ORDER BY niche_type, created_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._row_to_strategy(row) for row in rows]
    
    def generate_execution_plan(
        self,
        goal: GrowthGoal,
        strategy: NicheStrategy,
        budget_usd: float = None,
        timeline_weeks: int = None,
    ) -> StrategyPlan:
        """Generate customized execution plan for a goal based on strategy."""
        budget = budget_usd or goal.budget_usd
        timeline = timeline_weeks or sum(p.duration_weeks for p in strategy.phases)
        
        # Filter tactics based on goal's target platforms and current phase
        relevant_tactics = []
        for phase in strategy.phases:
            for tactic in phase.tactics:
                # Check if tactic platform matches goal's target platforms
                if tactic.platform.value in [p.lower() for p in goal.target_platforms] or \
                   tactic.campaign_type in (CampaignType.SEO, CampaignType.ASO, CampaignType.EMAIL, CampaignType.CONTENT):
                    relevant_tactics.append(tactic)
        
        # Budget allocation across tactics
        total_tactic_budget = sum(t.budget_usd for t in relevant_tactics)
        budget_allocation = {}
        if total_tactic_budget > 0 and budget > 0:
            for tactic in relevant_tactics:
                allocation = budget * (tactic.budget_usd / total_tactic_budget)
                budget_allocation[tactic.name] = round(allocation, 2)
        
        # Generate milestones
        milestones = []
        week = 0
        for phase in strategy.phases:
            week += phase.duration_weeks
            milestones.append({
                "week": week,
                "phase": phase.name,
                "criteria": phase.exit_criteria,
                "description": f"Complete {phase.name}: {phase.description}",
            })
        
        # Risk assessment
        risk_assessment = {
            "budget_risk": "high" if budget < total_tactic_budget * 0.5 else "medium" if budget < total_tactic_budget else "low",
            "timeline_risk": "high" if timeline < sum(p.duration_weeks for p in strategy.phases) * 0.7 else "low",
            "platform_risk": self._assess_platform_risk(goal, relevant_tactics),
            "competition_risk": "medium",  # Would analyze based on niche
            "execution_risk": "medium",  # Would assess based on team size/experience
        }
        
        return StrategyPlan(
            goal_id=goal.id,
            strategy_id=strategy.id,
            tactics=relevant_tactics,
            timeline={"total_weeks": timeline, "phases": len(strategy.phases)},
            budget_allocation=budget_allocation,
            milestones=milestones,
            risk_assessment=risk_assessment,
        )
    
    def _assess_platform_risk(self, goal: GrowthGoal, tactics: List[Tactic]) -> str:
        """Assess risk based on platform dependencies."""
        platforms_needed = set(t.platform for t in tactics)
        platforms_available = set(goal.target_platforms)
        
        missing = platforms_needed - platforms_available
        if len(missing) > 2:
            return "high"
        elif len(missing) > 0:
            return "medium"
        return "low"
    
    def _row_to_strategy(self, row) -> NicheStrategy:
        data = {
            "id": row["id"],
            "niche_type": NicheType(row["niche_type"]),
            "name": row["name"],
            "description": row["description"],
            "benchmarks": json.loads(row["benchmarks"]),
            "recommended_stack": json.loads(row["recommended_stack"]),
            "key_metrics": json.loads(row["key_metrics"]),
            "common_pitfalls": json.loads(row["common_pitfalls"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        
        phases_data = json.loads(row["phases"])
        phases = []
        for p in phases_data:
            tactics = [Tactic(**t) for t in p.get("tactics", [])]
            phases.append(StrategyPhase(
                name=p["name"],
                description=p["description"],
                order=p["order"],
                duration_weeks=p["duration_weeks"],
                tactics=tactics,
                entry_criteria=p.get("entry_criteria", {}),
                exit_criteria=p.get("exit_criteria", {}),
            ))
        data["phases"] = phases
        return NicheStrategy(**data)