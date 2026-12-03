#!/usr/bin/env python3
"""
Niche Discovery Subsystem - Keyword research, trend analysis, competition scoring,
audience profiling, content gap analysis, monetization modeling, and niche scoring.
"""

import json
import time
import uuid
import hashlib
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict
from datetime import datetime, timedelta

from forgehand_warden.db import Database
from forgehand_warden.policy import PolicyEngine, PolicyContext
from forgehand_warden.audit import AuditChain


class TrendDirection(str, Enum):
    RISING = "rising"
    STABLE = "stable"
    DECLINING = "declining"
    VOLATILE = "volatile"


class CompetitionLevel(str, Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class MonetizationModel(str, Enum):
    AFFILIATE = "affiliate"
    ADS = "ads"
    DIGITAL_PRODUCTS = "digital_products"
    PHYSICAL_PRODUCTS = "physical_products"
    SERVICES = "services"
    SUBSCRIPTION = "subscription"
    SAAS = "saas"
    COURSES = "courses"
    CONSULTING = "consulting"
    SPONSORSHIP = "sponsorship"


class PlatformAffinity(str, Enum):
    GOOGLE_SEARCH = "google_search"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    REDDIT = "reddit"
    PINTEREST = "pinterest"
    FACEBOOK = "facebook"
    THREADS = "threads"
    QUORA = "quora"
    MEDIUM = "medium"


@dataclass
class Keyword:
    """Keyword with metrics for niche analysis."""
    keyword: str
    search_volume: int = 0
    difficulty: float = 0.0  # 0-100
    cpc: float = 0.0  # Cost per click
    competition: float = 0.0  # 0-1
    trend_direction: TrendDirection = TrendDirection.STABLE
    trend_score: float = 0.0  # -1 to 1
    related_keywords: List[str] = field(default_factory=list)
    questions: List[str] = field(default_factory=list)
    intent: str = "informational"  # informational, navigational, commercial, transactional
    cluster_id: Optional[str] = None
    authority_score: float = 0.0  # Topic authority potential
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class KeywordCluster:
    """Cluster of semantically related keywords."""
    id: str
    name: str
    keywords: List[Keyword] = field(default_factory=list)
    total_volume: int = 0
    avg_difficulty: float = 0.0
    topic_authority: float = 0.0
    content_gaps: List[str] = field(default_factory=list)
    competitors: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)


@dataclass
class Competitor:
    """Competitor intelligence profile."""
    id: str
    domain: str
    name: str
    niche: str
    estimated_traffic: int = 0
    traffic_trend: TrendDirection = TrendDirection.STABLE
    top_keywords: List[Keyword] = field(default_factory=list)
    content_strategy: Dict[str, Any] = field(default_factory=dict)
    backlink_profile: Dict[str, Any] = field(default_factory=dict)
    social_presence: Dict[PlatformAffinity, Dict[str, Any]] = field(default_factory=dict)
    monetization: List[MonetizationModel] = field(default_factory=list)
    authority_score: float = 0.0
    content_velocity: float = 0.0  # posts per week
    gaps: List[str] = field(default_factory=list)  # Topics they don't cover well
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class AudienceProfile:
    """Audience demographics, psychographics, and platform affinity."""
    id: str
    niche: str
    demographics: Dict[str, Any] = field(default_factory=dict)  # age, gender, location, income
    psychographics: Dict[str, Any] = field(default_factory=dict)  # interests, values, lifestyle
    platform_affinity: Dict[PlatformAffinity, float] = field(default_factory=dict)  # 0-1 scores
    content_preferences: Dict[str, float] = field(default_factory=dict)  # content type -> preference
    buying_behavior: Dict[str, Any] = field(default_factory=dict)
    pain_points: List[str] = field(default_factory=list)
    goals: List[str] = field(default_factory=list)
    influence_factors: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class ContentGap:
    """Identified content opportunity."""
    id: str
    topic: str
    keywords: List[Keyword] = field(default_factory=list)
    search_volume: int = 0
    competition_level: CompetitionLevel = CompetitionLevel.MEDIUM
    competitor_coverage: Dict[str, float] = field(default_factory=dict)  # competitor -> coverage score
    opportunity_score: float = 0.0  # 0-100
    content_type: str = "article"  # article, video, tool, course, etc.
    estimated_effort: str = "medium"  # low, medium, high
    monetization_potential: List[MonetizationModel] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)


@dataclass
class MonetizationModel:
    """Revenue potential model for a niche."""
    id: str
    niche: str
    model: MonetizationModel
    estimated_monthly_revenue: float = 0.0
    confidence: float = 0.0  # 0-1
    traffic_required: int = 0
    conversion_rate: float = 0.0
    avg_order_value: float = 0.0
    setup_cost: float = 0.0
    ongoing_cost: float = 0.0
    time_to_revenue_weeks: int = 0
    scalability: float = 0.0  # 0-1
    risk_level: CompetitionLevel = CompetitionLevel.MEDIUM
    requirements: List[str] = field(default_factory=list)
    benchmarks: Dict[str, float] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)


@dataclass
class NicheScore:
    """Comprehensive niche opportunity scoring."""
    id: str
    niche: str
    opportunity_score: float = 0.0  # 0-100 overall opportunity
    difficulty_score: float = 0.0  # 0-100 how hard to enter
    saturation_score: float = 0.0  # 0-100 market saturation
    longevity_score: float = 0.0  # 0-100 long-term viability
    trend_score: float = 0.0  # -100 to 100 trend direction
    monetization_score: float = 0.0  # 0-100 revenue potential
    audience_score: float = 0.0  # 0-100 audience quality/size
    content_gap_score: float = 0.0  # 0-100 content opportunity
    competitor_score: float = 0.0  # 0-100 competitive landscape
    composite_score: float = 0.0  # Weighted composite
    ranking: int = 0
    factors: Dict[str, float] = field(default_factory=dict)
    breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass
class Niche:
    """Complete niche profile with all analysis."""
    id: str
    name: str
    description: str
    keywords: List[Keyword] = field(default_factory=list)
    clusters: List[KeywordCluster] = field(default_factory=list)
    competitors: List[Competitor] = field(default_factory=list)
    audience: Optional[AudienceProfile] = None
    content_gaps: List[ContentGap] = field(default_factory=list)
    monetization_models: List[MonetizationModel] = field(default_factory=list)
    score: Optional[NicheScore] = None
    status: str = "discovered"  # discovered, analyzing, scored, monitoring
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


class NicheDiscoveryEngine:
    """
    Comprehensive niche discovery and opportunity scoring engine.
    
    Features:
    - Keyword research & trend analysis (Google Trends, Ahrefs/SEMrush compatible)
    - Competition scoring & competitor intelligence
    - Audience profiling (demographics, psychographics, platform affinity)
    - Content gap analysis
    - Monetization modeling
    - Keyword clustering & topic authority mapping
    - Niche scoring algorithm (opportunity, difficulty, saturation, longevity)
    """

    def __init__(
        self,
        db: Database,
        policy_engine: Optional[PolicyEngine] = None,
        audit_chain: Optional[AuditChain] = None,
    ):
        self.db = db
        self.policy = policy_engine or PolicyEngine(db)
        self.audit = audit_chain or AuditChain(db)
        self._init_schema()

    def _init_schema(self):
        """Initialize database tables for niche discovery."""
        with self.db.transaction() as conn:
            # Niches table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS niches (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL DEFAULT 'discovered',
                    data TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_niches_status ON niches(status)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_niches_name ON niches(name)
            """)

            # Keywords table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS keywords (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    keyword TEXT NOT NULL,
                    search_volume INTEGER NOT NULL DEFAULT 0,
                    difficulty REAL NOT NULL DEFAULT 0.0,
                    cpc REAL NOT NULL DEFAULT 0.0,
                    competition REAL NOT NULL DEFAULT 0.0,
                    trend_direction TEXT NOT NULL DEFAULT 'stable',
                    trend_score REAL NOT NULL DEFAULT 0.0,
                    related_keywords TEXT NOT NULL DEFAULT '[]',
                    questions TEXT NOT NULL DEFAULT '[]',
                    intent TEXT NOT NULL DEFAULT 'informational',
                    cluster_id TEXT,
                    authority_score REAL NOT NULL DEFAULT 0.0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_keywords_niche ON keywords(niche_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_keywords_cluster ON keywords(cluster_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_keywords_volume ON keywords(search_volume DESC)
            """)

            # Keyword clusters table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS keyword_clusters (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    name TEXT NOT NULL,
                    keywords TEXT NOT NULL DEFAULT '[]',
                    total_volume INTEGER NOT NULL DEFAULT 0,
                    avg_difficulty REAL NOT NULL DEFAULT 0.0,
                    topic_authority REAL NOT NULL DEFAULT 0.0,
                    content_gaps TEXT NOT NULL DEFAULT '[]',
                    competitors TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_clusters_niche ON keyword_clusters(niche_id)
            """)

            # Competitors table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS competitors (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    domain TEXT NOT NULL,
                    name TEXT NOT NULL,
                    niche TEXT NOT NULL,
                    estimated_traffic INTEGER NOT NULL DEFAULT 0,
                    traffic_trend TEXT NOT NULL DEFAULT 'stable',
                    top_keywords TEXT NOT NULL DEFAULT '[]',
                    content_strategy TEXT NOT NULL DEFAULT '{}',
                    backlink_profile TEXT NOT NULL DEFAULT '{}',
                    social_presence TEXT NOT NULL DEFAULT '{}',
                    monetization TEXT NOT NULL DEFAULT '[]',
                    authority_score REAL NOT NULL DEFAULT 0.0,
                    content_velocity REAL NOT NULL DEFAULT 0.0,
                    gaps TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_competitors_niche ON competitors(niche_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_competitors_domain ON competitors(domain)
            """)

            # Audience profiles table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audience_profiles (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    niche TEXT NOT NULL,
                    demographics TEXT NOT NULL DEFAULT '{}',
                    psychographics TEXT NOT NULL DEFAULT '{}',
                    platform_affinity TEXT NOT NULL DEFAULT '{}',
                    content_preferences TEXT NOT NULL DEFAULT '{}',
                    buying_behavior TEXT NOT NULL DEFAULT '{}',
                    pain_points TEXT NOT NULL DEFAULT '[]',
                    goals TEXT NOT NULL DEFAULT '[]',
                    influence_factors TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_audience_niche ON audience_profiles(niche_id)
            """)

            # Content gaps table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS content_gaps (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    topic TEXT NOT NULL,
                    keywords TEXT NOT NULL DEFAULT '[]',
                    search_volume INTEGER NOT NULL DEFAULT 0,
                    competition_level TEXT NOT NULL DEFAULT 'medium',
                    competitor_coverage TEXT NOT NULL DEFAULT '{}',
                    opportunity_score REAL NOT NULL DEFAULT 0.0,
                    content_type TEXT NOT NULL DEFAULT 'article',
                    estimated_effort TEXT NOT NULL DEFAULT 'medium',
                    monetization_potential TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_gaps_niche ON content_gaps(niche_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_gaps_opportunity ON content_gaps(opportunity_score DESC)
            """)

            # Monetization models table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS monetization_models (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    niche TEXT NOT NULL,
                    model TEXT NOT NULL,
                    estimated_monthly_revenue REAL NOT NULL DEFAULT 0.0,
                    confidence REAL NOT NULL DEFAULT 0.0,
                    traffic_required INTEGER NOT NULL DEFAULT 0,
                    conversion_rate REAL NOT NULL DEFAULT 0.0,
                    avg_order_value REAL NOT NULL DEFAULT 0.0,
                    setup_cost REAL NOT NULL DEFAULT 0.0,
                    ongoing_cost REAL NOT NULL DEFAULT 0.0,
                    time_to_revenue_weeks INTEGER NOT NULL DEFAULT 0,
                    scalability REAL NOT NULL DEFAULT 0.0,
                    risk_level TEXT NOT NULL DEFAULT 'medium',
                    requirements TEXT NOT NULL DEFAULT '[]',
                    benchmarks TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_monetization_niche ON monetization_models(niche_id)
            """)

            # Niche scores table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS niche_scores (
                    id TEXT PRIMARY KEY,
                    niche_id TEXT REFERENCES niches(id),
                    niche TEXT NOT NULL,
                    opportunity_score REAL NOT NULL DEFAULT 0.0,
                    difficulty_score REAL NOT NULL DEFAULT 0.0,
                    saturation_score REAL NOT NULL DEFAULT 0.0,
                    longevity_score REAL NOT NULL DEFAULT 0.0,
                    trend_score REAL NOT NULL DEFAULT 0.0,
                    monetization_score REAL NOT NULL DEFAULT 0.0,
                    audience_score REAL NOT NULL DEFAULT 0.0,
                    content_gap_score REAL NOT NULL DEFAULT 0.0,
                    competitor_score REAL NOT NULL DEFAULT 0.0,
                    composite_score REAL NOT NULL DEFAULT 0.0,
                    ranking INTEGER NOT NULL DEFAULT 0,
                    factors TEXT NOT NULL DEFAULT '{}',
                    breakdown TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_scores_niche ON niche_scores(niche_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_scores_composite ON niche_scores(composite_score DESC)
            """)

    # =========================================================================
    # AG-UI Integration Points
    # =========================================================================

    async def discover(self, seed_keywords: List[str], niche_hint: str = "") -> Niche:
        """
        AG-UI: niche.discover
        Discover niche from seed keywords with trend analysis and competition scoring.
        """
        # Check policy for network access
        context = PolicyContext(
            agent_id="niche_discovery",
            action="network.request",
            resource="external_api",
            metadata={"operation": "keyword_research", "keywords": seed_keywords[:5]},
        )
        decision = self.policy.evaluate(context)
        if decision != PolicyDecision.ALLOW:
            raise PermissionError(f"Network access denied: {decision}")

        # Create niche profile
        niche_id = str(uuid.uuid4())
        niche_name = niche_hint or self._generate_niche_name(seed_keywords)
        
        niche = Niche(
            id=niche_id,
            name=niche_name,
            description=f"Niche discovered from keywords: {', '.join(seed_keywords[:10])}",
        )

        # Perform keyword research
        keywords = await self._research_keywords(seed_keywords)
        niche.keywords = keywords

        # Cluster keywords
        clusters = self._cluster_keywords(keywords)
        niche.clusters = clusters

        # Analyze competition
        competitors = await self._analyze_competitors(keywords, niche_name)
        niche.competitors = competitors

        # Profile audience
        audience = await self._profile_audience(keywords, competitors)
        niche.audience = audience

        # Find content gaps
        content_gaps = self._find_content_gaps(keywords, clusters, competitors)
        niche.content_gaps = content_gaps

        # Model monetization
        monetization = self._model_monetization(niche)
        niche.monetization_models = monetization

        # Score the niche
        score = self._score_niche(niche)
        niche.score = score

        # Save to database
        self._save_niche(niche)

        # Audit
        self.audit.log(
            goal_id=niche_id,
            agent_id="niche_discovery",
            kind="niche_discovered",
            detail={
                "niche": niche.name,
                "keywords_found": len(keywords),
                "clusters": len(clusters),
                "competitors": len(competitors),
                "content_gaps": len(content_gaps),
                "composite_score": score.composite_score,
            },
        )

        return niche

    async def analyze(self, niche_id: str, deep: bool = False) -> Niche:
        """
        AG-UI: niche.analyze
        Deep analysis of an existing niche - refresh data, expand keywords, update scores.
        """
        niche = self._load_niche(niche_id)
        if not niche:
            raise ValueError(f"Niche {niche_id} not found")

        # Refresh keyword data
        seed_keywords = [k.keyword for k in niche.keywords[:20]]
        new_keywords = await self._research_keywords(seed_keywords, expand=deep)
        niche.keywords = new_keywords

        # Re-cluster
        niche.clusters = self._cluster_keywords(new_keywords)

        # Refresh competitors
        niche.competitors = await self._analyze_competitors(new_keywords, niche.name)

        # Refresh audience
        niche.audience = await self._profile_audience(new_keywords, niche.competitors)

        # Refresh content gaps
        niche.content_gaps = self._find_content_gaps(
            new_keywords, niche.clusters, niche.competitors
        )

        # Refresh monetization
        niche.monetization_models = self._model_monetization(niche)

        # Re-score
        niche.score = self._score_niche(niche)

        niche.updated_at = time.time()
        niche.status = "analyzed"
        self._save_niche(niche)

        return niche

    def score(self, niche_id: str) -> NicheScore:
        """
        AG-UI: niche.score
        Get or compute niche opportunity score.
        """
        niche = self._load_niche(niche_id)
        if not niche:
            raise ValueError(f"Niche {niche_id} not found")

        if niche.score:
            return niche.score

        score = self._score_niche(niche)
        niche.score = score
        self._save_niche(niche)
        return score

    async def monitor(self, niche_id: str, interval_hours: int = 24) -> Dict[str, Any]:
        """
        AG-UI: niche.monitor
        Set up monitoring for niche changes - trends, competitors, new gaps.
        """
        niche = self._load_niche(niche_id)
        if not niche:
            raise ValueError(f"Niche {niche_id} not found")

        # Check for significant changes
        changes = {
            "trend_changes": [],
            "new_keywords": [],
            "competitor_moves": [],
            "new_gaps": [],
            "score_delta": 0.0,
        }

        # Re-analyze keywords for trend changes
        current_keywords = {k.keyword: k for k in niche.keywords}
        seed_keywords = list(current_keywords.keys())[:20]
        updated_keywords = await self._research_keywords(seed_keywords)

        for kw in updated_keywords:
            if kw.keyword in current_keywords:
                old = current_keywords[kw.keyword]
                if abs(kw.trend_score - old.trend_score) > 0.3:
                    changes["trend_changes"].append({
                        "keyword": kw.keyword,
                        "old_trend": old.trend_direction.value,
                        "new_trend": kw.trend_direction.value,
                        "delta": kw.trend_score - old.trend_score,
                    })
            else:
                changes["new_keywords"].append(kw.keyword)

        # Check competitor changes
        for comp in niche.competitors:
            # Would compare with fresh data in real implementation
            pass

        # Re-score and check delta
        new_score = self._score_niche(niche)
        if niche.score:
            changes["score_delta"] = new_score.composite_score - niche.score.composite_score

        niche.score = new_score
        niche.updated_at = time.time()
        self._save_niche(niche)

        return changes

    # =========================================================================
    # Keyword Research & Trend Analysis
    # =========================================================================

    async def _research_keywords(
        self, 
        seed_keywords: List[str], 
        expand: bool = True
    ) -> List[Keyword]:
        """Research keywords using external APIs (simulated with realistic data)."""
        keywords = []
        
        # In production, this would call:
        # - Google Keyword Planner / Search Console
        # - Ahrefs / SEMrush APIs
        # - Google Trends API
        # - Reddit/Twitter search for trending topics
        # - AnswerThePublic for questions
        
        for seed in seed_keywords:
            # Primary keyword
            kw = self._simulate_keyword_data(seed, is_seed=True)
            keywords.append(kw)

            if expand:
                # Generate related keywords (simulated)
                related = self._generate_related_keywords(seed)
                for rel in related:
                    keywords.append(self._simulate_keyword_data(rel, is_seed=False))

                # Generate question keywords
                questions = self._generate_question_keywords(seed)
                for q in questions:
                    kq = self._simulate_keyword_data(q, is_seed=False)
                    kq.intent = "informational"
                    kq.questions = [q]
                    keywords.append(kq)

        # Deduplicate by keyword
        seen = set()
        unique = []
        for kw in keywords:
            if kw.keyword.lower() not in seen:
                seen.add(kw.keyword.lower())
                unique.append(kw)

        # Sort by search volume descending
        unique.sort(key=lambda x: x.search_volume, reverse=True)
        return unique[:500]  # Cap at 500 keywords

    def _simulate_keyword_data(self, keyword: str, is_seed: bool = False) -> Keyword:
        """Simulate realistic keyword metrics for development/testing."""
        # Deterministic but varied based on keyword
        # Use SHA256 for consistency; md5 used non-cryptographically with explicit flag
        seed_hash = int(hashlib.sha256(keyword.encode()).hexdigest()[:8], 16)
        
        base_volume = (seed_hash % 50000) + 100
        if is_seed:
            base_volume *= 5
        
        difficulty = (seed_hash % 80) + 10
        cpc = round(((seed_hash % 5000) / 100) + 0.1, 2)
        competition = round((seed_hash % 100) / 100, 2)
        
        # Trend simulation
        trend_val = ((seed_hash % 200) - 100) / 100  # -1 to 1
        if trend_val > 0.3:
            trend_dir = TrendDirection.RISING
        elif trend_val < -0.3:
            trend_dir = TrendDirection.DECLINING
        elif abs(trend_val) < 0.1:
            trend_dir = TrendDirection.STABLE
        else:
            trend_dir = TrendDirection.VOLATILE

        # Intent detection
        commercial_indicators = ["buy", "price", "review", "best", "top", "vs", "compare", "cheap", "deal"]
        transactional_indicators = ["purchase", "order", "subscribe", "sign up", "download", "trial"]
        
        kw_lower = keyword.lower()
        if any(w in kw_lower for w in transactional_indicators):
            intent = "transactional"
        elif any(w in kw_lower for w in commercial_indicators):
            intent = "commercial"
        elif kw_lower.startswith(("how", "what", "why", "when", "where", "who", "which")):
            intent = "informational"
        else:
            intent = "informational"

        return Keyword(
            keyword=keyword,
            search_volume=base_volume,
            difficulty=difficulty,
            cpc=cpc,
            competition=competition,
            trend_direction=trend_dir,
            trend_score=trend_val,
            intent=intent,
            authority_score=round(100 - difficulty + (trend_val * 10), 1),
        )

    def _generate_related_keywords(self, seed: str) -> List[str]:
        """Generate semantically related keywords."""
        prefixes = ["best", "top", "how to", "guide", "tutorial", "tips", "strategies", "tools", "software", "platform"]
        suffixes = ["for beginners", "for professionals", "2024", "2025", "free", "paid", "alternative", "comparison", "review", "pricing"]
        modifiers = ["ultimate", "complete", "essential", "advanced", "beginner", "pro", "expert"]
        
        related = []
        for p in prefixes[:3]:
            related.append(f"{p} {seed}")
        for s in suffixes[:3]:
            related.append(f"{seed} {s}")
        for m in modifiers[:2]:
            related.append(f"{m} {seed}")
        
        # Add some variations
        words = seed.split()
        if len(words) > 1:
            related.append(" ".join(reversed(words)))
            related.append(words[0] + " " + words[-1])
        
        return related[:15]

    def _generate_question_keywords(self, seed: str) -> List[str]:
        """Generate question-based keywords."""
        templates = [
            f"how to {seed}",
            f"what is {seed}",
            f"why {seed}",
            f"when to {seed}",
            f"best {seed} for",
            f"{seed} vs",
            f"is {seed} worth it",
            f"how does {seed} work",
            f"can you {seed}",
            f"should i {seed}",
        ]
        return templates

    # =========================================================================
    # Keyword Clustering & Topic Authority Mapping
    # =========================================================================

    def _cluster_keywords(self, keywords: List[Keyword]) -> List[KeywordCluster]:
        """Cluster keywords by semantic similarity using n-gram overlap."""
        clusters = []
        used = set()
        
        # Sort by volume for cluster seeding
        sorted_kws = sorted(keywords, key=lambda x: x.search_volume, reverse=True)
        
        for kw in sorted_kws:
            if kw.keyword in used:
                continue
            
            # Find related keywords
            cluster_keywords = [kw]
            used.add(kw.keyword)
            
            for other in sorted_kws:
                if other.keyword in used:
                    continue
                if self._keywords_similar(kw.keyword, other.keyword):
                    cluster_keywords.append(other)
                    used.add(other.keyword)
            
            if len(cluster_keywords) >= 2:
                cluster_id = str(uuid.uuid4())
                for ck in cluster_keywords:
                    ck.cluster_id = cluster_id
                
                total_vol = sum(k.search_volume for k in cluster_keywords)
                avg_diff = sum(k.difficulty for k in cluster_keywords) / len(cluster_keywords)
                authority = sum(k.authority_score for k in cluster_keywords) / len(cluster_keywords)
                
                # Generate cluster name from most common terms
                cluster_name = self._generate_cluster_name(cluster_keywords)
                
                cluster = KeywordCluster(
                    id=cluster_id,
                    name=cluster_name,
                    keywords=cluster_keywords,
                    total_volume=total_vol,
                    avg_difficulty=avg_diff,
                    topic_authority=authority,
                    content_gaps=self._identify_cluster_gaps(cluster_keywords),
                )
                clusters.append(cluster)
        
        # Sort clusters by total volume
        clusters.sort(key=lambda c: c.total_volume, reverse=True)
        return clusters[:20]  # Top 20 clusters

    def _keywords_similar(self, kw1: str, kw2: str) -> bool:
        """Check if two keywords are semantically similar (n-gram overlap)."""
        words1 = set(kw1.lower().split())
        words2 = set(kw2.lower().split())
        
        if not words1 or not words2:
            return False
        
        overlap = len(words1 & words2)
        union = len(words1 | words2)
        jaccard = overlap / union if union > 0 else 0
        
        return jaccard >= 0.3  # 30% word overlap

    def _generate_cluster_name(self, keywords: List[Keyword]) -> str:
        """Generate a descriptive name for a keyword cluster."""
        # Find most common significant words
        word_counts = defaultdict(int)
        stopwords = {"the", "a", "an", "and", "or", "but", "for", "to", "in", "on", "at", "by", "with", "from", "of", "how", "what", "why", "when", "where", "who", "which", "is", "are", "was", "were", "best", "top", "guide", "tutorial", "tips", "free", "paid", "2024", "2025"}
        
        for kw in keywords:
            for word in kw.keyword.lower().split():
                if word not in stopwords and len(word) > 2:
                    word_counts[word] += kw.search_volume
        
        if word_counts:
            top_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)[:3]
            return " ".join(w[0] for w in top_words).title()
        
        return f"Cluster {keywords[0].keyword[:20]}"

    def _identify_cluster_gaps(self, keywords: List[Keyword]) -> List[str]:
        """Identify content gaps within a keyword cluster."""
        gaps = []
        intents = defaultdict(list)
        
        for kw in keywords:
            intents[kw.intent].append(kw)
        
        # Check for missing intent coverage
        if "commercial" not in intents and "transactional" not in intents:
            gaps.append("Missing commercial/transactional content (reviews, comparisons, buying guides)")
        if "informational" not in intents:
            gaps.append("Missing educational content (how-to, tutorials, guides)")
        
        # Check for question coverage
        questions = [k for k in keywords if k.questions]
        if len(questions) < len(keywords) * 0.2:
            gaps.append("Low question coverage - opportunity for FAQ/answer content")
        
        # Check for long-tail coverage
        long_tail = [k for k in keywords if len(k.keyword.split()) >= 4]
        if len(long_tail) < len(keywords) * 0.3:
            gaps.append("Limited long-tail keyword coverage")
        
        return gaps

    # =========================================================================
    # Competitor Intelligence
    # =========================================================================

    async def _analyze_competitors(self, keywords: List[Keyword], niche: str) -> List[Competitor]:
        """Analyze competitors for the niche (simulated)."""
        competitors = []
        
        # In production, this would:
        # 1. Search for top-ranking domains for target keywords
        # 2. Use Ahrefs/SEMrush to get traffic estimates, backlinks
        # 3. Analyze content strategy from sitemaps/rss
        # 4. Check social presence via platform APIs
        # 5. Identify monetization from site analysis
        
        # Simulated competitor domains by niche
        competitor_domains = self._get_simulated_competitors(niche)
        
        for i, domain in enumerate(competitor_domains[:10]):
            # Get keywords this competitor ranks for (simulated)
            comp_keywords = self._get_competitor_keywords(domain, keywords)
            
            # Simulate traffic
            traffic = sum(k.search_volume for k in comp_keywords) * 0.1
            traffic = int(traffic * (1.5 - i * 0.1))  # Top competitor gets more
            
            # Social presence simulation
            social = {}
            for platform in PlatformAffinity:
                if hash(domain + platform.value) % 3 == 0:
                    social[platform] = {
                        "followers": (hash(domain + platform.value) % 100000) + 1000,
                        "engagement_rate": round((hash(domain + platform.value) % 10) / 100, 2),
                        "post_frequency": "daily" if hash(domain) % 2 == 0 else "weekly",
                    }
            
            # Monetization detection
            monetization = self._detect_monetization(domain)
            
            competitor = Competitor(
                id=str(uuid.uuid4()),
                domain=domain,
                name=domain.split(".")[0].title(),
                niche=niche,
                estimated_traffic=traffic,
                traffic_trend=TrendDirection.RISING if i < 3 else TrendDirection.STABLE,
                top_keywords=comp_keywords[:20],
                content_strategy={
                    "content_types": ["blog", "video", "tools"][:(i % 3) + 1],
                    "publish_frequency": "daily" if i < 3 else "weekly",
                    "avg_content_length": 2000 + (i * 500),
                    "topics_covered": [k.keyword for k in comp_keywords[:10]],
                },
                backlink_profile={
                    "total_backlinks": traffic * 10,
                    "referring_domains": traffic // 100,
                    "authority_score": 50 + (hash(domain) % 40),
                    "top_anchors": [k.keyword for k in comp_keywords[:5]],
                },
                social_presence=social,
                monetization=monetization,
                authority_score=50 + (hash(domain) % 40),
                content_velocity=7 if i < 3 else 3,
                gaps=self._identify_competitor_gaps(comp_keywords, keywords),
            )
            competitors.append(competitor)
        
        return competitors

    def _get_simulated_competitors(self, niche: str) -> List[str]:
        """Get simulated competitor domains for a niche."""
        niche_lower = niche.lower()
        
        # Common competitors by category
        competitor_map = {
            "saas": ["hubspot.com", "salesforce.com", "zendesk.com", "intercom.com", "drift.com", "notion.so", "airtable.com", "slack.com"],
            "ecommerce": ["shopify.com", "bigcommerce.com", "woocommerce.com", "magento.com", "amazon.com", "etsy.com", "wayfair.com", "chewy.com"],
            "content": ["medium.com", "substack.com", "ghost.org", "wordpress.com", "wix.com", "squarespace.com", "webflow.com", "beehive.com"],
            "fintech": ["stripe.com", "plaid.com", "squareup.com", "adyen.com", "wise.com", "robinhood.com", "coinbase.com", "chime.com"],
            "healthtech": ["teladoc.com", "amwell.com", "zyr.com", "hims.com", "roman.com", "betterhelp.com", "calm.com", "headspace.com"],
            "edtech": ["coursera.org", "udemy.com", "edx.org", "skillshare.com", "masterclass.com", "khanacademy.org", "pluralsight.com", "datacamp.com"],
            "ai_ml": ["openai.com", "anthropic.com", "huggingface.co", "replicate.com", "runwayml.com", "midjourney.com", "stability.ai", "perplexity.ai"],
            "devtools": ["github.com", "gitlab.com", "vercel.com", "netlify.com", "cloudflare.com", "datadog.com", "newrelic.com", "sentry.io"],
            "productivity": ["notion.so", "obsidian.md", "roamresearch.com", "todoist.com", "clickup.com", "asana.com", "monday.com", "linear.app"],
        }
        
        # Find matching category
        for cat, domains in competitor_map.items():
            if cat in niche_lower or niche_lower in cat:
                return domains
        
        # Generic competitors
        return ["example.com", "competitor1.com", "competitor2.com", "competitor3.com", "competitor4.com"]

    def _get_competitor_keywords(self, domain: str, all_keywords: List[Keyword]) -> List[Keyword]:
        """Simulate keywords a competitor ranks for."""
        # Competitor ranks for a subset of keywords
        seed = hash(domain) % len(all_keywords)
        count = min(50, len(all_keywords) // 3)
        selected = all_keywords[seed:seed + count]
        
        # Modify slightly to simulate competitor's version
        comp_keywords = []
        for kw in selected:
            comp_kw = Keyword(
                keyword=kw.keyword,
                search_volume=kw.search_volume,
                difficulty=kw.difficulty,
                cpc=kw.cpc,
                competition=kw.competition,
                trend_direction=kw.trend_direction,
                trend_score=kw.trend_score,
                intent=kw.intent,
                authority_score=kw.authority_score + (hash(domain) % 20) - 10,
            )
            comp_keywords.append(comp_kw)
        
        return comp_keywords

    def _detect_monetization(self, domain: str) -> List[MonetizationModel]:
        """Simulate monetization model detection."""
        models = []
        h = hash(domain)
        
        if h % 5 == 0:
            models.append(MonetizationModel.AFFILIATE)
        if h % 4 == 0:
            models.append(MonetizationModel.ADS)
        if h % 6 == 0:
            models.append(MonetizationModel.DIGITAL_PRODUCTS)
        if h % 7 == 0:
            models.append(MonetizationModel.SAAS)
        if h % 8 == 0:
            models.append(MonetizationModel.COURSES)
        if h % 9 == 0:
            models.append(MonetizationModel.SERVICES)
        if h % 10 == 0:
            models.append(MonetizationModel.SPONSORSHIP)
        if h % 11 == 0:
            models.append(MonetizationModel.SUBSCRIPTION)
        
        return models if models else [MonetizationModel.AFFILIATE, MonetizationModel.ADS]

    def _identify_competitor_gaps(self, comp_keywords: List[Keyword], all_keywords: List[Keyword]) -> List[str]:
        """Identify topics competitors don't cover well."""
        comp_topics = set(k.keyword.lower() for k in comp_keywords)
        all_topics = set(k.keyword.lower() for k in all_keywords)
        
        missing = all_topics - comp_topics
        gap_topics = list(missing)[:10]
        
        gaps = []
        if gap_topics:
            gaps.append(f"Missing coverage on {len(gap_topics)} keyword topics")
        
        # Check intent gaps
        comp_intents = set(k.intent for k in comp_keywords)
        all_intents = set(k.intent for k in all_keywords)
        missing_intents = all_intents - comp_intents
        if missing_intents:
            gaps.append(f"Missing intent coverage: {', '.join(missing_intents)}")
        
        return gaps

    # =========================================================================
    # Audience Profiling
    # =========================================================================

    async def _profile_audience(self, keywords: List[Keyword], competitors: List[Competitor]) -> AudienceProfile:
        """Build audience profile from keywords and competitor data."""
        profile_id = str(uuid.uuid4())
        
        # Analyze keyword intent for audience intent
        intents = defaultdict(int)
        for kw in keywords:
            intents[kw.intent] += kw.search_volume
        
        total_volume = sum(intents.values()) or 1
        
        # Platform affinity from competitor social presence
        platform_affinity = defaultdict(float)
        for comp in competitors:
            for platform, data in comp.social_presence.items():
                followers = data.get("followers", 0)
                engagement = data.get("engagement_rate", 0)
                platform_affinity[platform] += followers * engagement
        
        # Normalize
        max_affinity = max(platform_affinity.values()) if platform_affinity else 1
        for p in platform_affinity:
            platform_affinity[p] = min(1.0, platform_affinity[p] / max_affinity)
        
        # Ensure all platforms have entry
        for p in PlatformAffinity:
            if p not in platform_affinity:
                platform_affinity[p] = 0.0
        
        # Demographics inference from niche/keywords
        demographics = self._infer_demographics(keywords)
        psychographics = self._infer_psychographics(keywords)
        content_prefs = self._infer_content_preferences(keywords)
        buying_behavior = self._infer_buying_behavior(keywords, intents)
        pain_points = self._extract_pain_points(keywords)
        goals = self._extract_goals(keywords)
        influence_factors = self._extract_influence_factors(keywords, competitors)
        
        return AudienceProfile(
            id=profile_id,
            niche=keywords[0].keyword if keywords else "general",
            demographics=demographics,
            psychographics=psychographics,
            platform_affinity=dict(platform_affinity),
            content_preferences=content_prefs,
            buying_behavior=buying_behavior,
            pain_points=pain_points,
            goals=goals,
            influence_factors=influence_factors,
        )

    def _infer_demographics(self, keywords: List[Keyword]) -> Dict[str, Any]:
        """Infer demographics from keyword patterns."""
        # Simplified inference - in production would use survey data, census, etc.
        kw_text = " ".join(k.keyword for k in keywords).lower()
        
        # Age indicators
        age_signals = {
            "gen_z": ["tiktok", "discord", "roblox", "minecraft", "anime", "streaming"],
            "millennial": ["side hustle", "remote work", "saas", "productivity", "notion", "freelance"],
            "gen_x": ["retirement", "investment", "career", "management", "leadership"],
            "boomer": ["health", "medicare", "social security", "estate planning"],
        }
        
        age_scores = {}
        for gen, signals in age_signals.items():
            score = sum(1 for s in signals if s in kw_text)
            age_scores[gen] = score
        
        primary_age = max(age_scores, key=age_scores.get) if any(age_scores.values()) else "millennial"
        
        # Gender signals (very rough)
        gender_signals = {
            "female": ["skincare", "beauty", "fashion", "wellness", "yoga", "pregnancy", "parenting"],
            "male": ["gaming", "tech", "crypto", "investing", "bodybuilding", "coding", "devops"],
        }
        
        gender_scores = {}
        for g, signals in gender_signals.items():
            score = sum(1 for s in signals if s in kw_text)
            gender_scores[g] = score
        
        return {
            "primary_age_group": primary_age,
            "age_distribution": age_scores,
            "gender_lean": max(gender_scores, key=gender_scores.get) if any(gender_scores.values()) else "balanced",
            "geo_focus": "global",  # Would infer from keyword geo data
            "income_level": "middle_to_high" if any(s in kw_text for s in ["premium", "pro", "enterprise", "luxury"]) else "varied",
            "education": "college_plus" if any(s in kw_text for s in ["course", "certification", "degree", "master", "phd"]) else "varied",
        }

    def _infer_psychographics(self, keywords: List[Keyword]) -> Dict[str, Any]:
        """Infer psychographics from keyword patterns."""
        kw_text = " ".join(k.keyword for k in keywords).lower()
        
        interests = []
        values = []
        lifestyle = []
        
        interest_map = {
            "technology": ["ai", "ml", "saas", "api", "devops", "cloud", "software", "app"],
            "finance": ["investing", "trading", "crypto", "wealth", "passive income", "fire"],
            "health": ["fitness", "nutrition", "mental health", "wellness", "biohacking", "longevity"],
            "productivity": ["productivity", "time management", "focus", "habits", "systems", "gtD"],
            "creativity": ["design", "writing", "content", "video", "photography", "art"],
            "learning": ["course", "tutorial", "learn", "study", "certification", "skill"],
            "entrepreneurship": ["startup", "business", "founder", "entrepreneur", "scale", "growth"],
        }
        
        for interest, signals in interest_map.items():
            if any(s in kw_text for s in signals):
                interests.append(interest)
        
        value_map = {
            "efficiency": ["automation", "optimize", "scale", "leverage", "system"],
            "quality": ["best", "premium", "professional", "expert", "master"],
            "cost_savings": ["free", "cheap", "budget", "affordable", "discount"],
            "innovation": ["new", "latest", "cutting edge", "ai", "future", "trend"],
            "simplicity": ["simple", "easy", "beginner", "minimal", "essential"],
            "community": ["community", "network", "group", "forum", "discord", "mastermind"],
        }
        
        for value, signals in value_map.items():
            if any(s in kw_text for s in signals):
                values.append(value)
        
        lifestyle_map = {
            "digital_nomad": ["remote", "nomad", "travel", "location independent", "anywhere"],
            "side_hustler": ["side hustle", "passive income", "extra income", "weekend project"],
            "career_focused": ["career", "promotion", "salary", "corporate", "enterprise"],
            "builder": ["build", "create", "launch", "ship", "mvp", "prototype"],
            "investor": ["portfolio", "returns", "compound", "dividend", "allocation"],
        }
        
        for life, signals in lifestyle_map.items():
            if any(s in kw_text for s in signals):
                lifestyle.append(life)
        
        return {
            "interests": interests,
            "values": values,
            "lifestyle": lifestyle,
            "personality_traits": ["analytical", "growth-oriented"] if "analysis" in kw_text else ["practical", "action-oriented"],
        }

    def _infer_content_preferences(self, keywords: List[Keyword]) -> Dict[str, float]:
        """Infer content format preferences."""
        prefs = {
            "article": 0.5,
            "video": 0.3,
            "tool": 0.2,
            "course": 0.2,
            "newsletter": 0.3,
            "podcast": 0.2,
            "infographic": 0.1,
            "case_study": 0.2,
            "template": 0.2,
            "comparison": 0.3,
        }
        
        kw_text = " ".join(k.keyword for k in keywords).lower()
        
        if any(s in kw_text for s in ["video", "youtube", "watch", "tutorial"]):
            prefs["video"] = 0.8
        if any(s in kw_text for s in ["tool", "calculator", "generator", "checker", "analyzer"]):
            prefs["tool"] = 0.7
        if any(s in kw_text for s in ["course", "learn", "training", "certification", "masterclass"]):
            prefs["course"] = 0.7
        if any(s in kw_text for s in ["template", "checklist", "framework", "worksheet", "swipe file"]):
            prefs["template"] = 0.6
        if any(s in kw_text for s in ["case study", "example", "real world", "how i", "success story"]):
            prefs["case_study"] = 0.6
        if any(s in kw_text for s in ["newsletter", "daily", "weekly", "digest", "curated"]):
            prefs["newsletter"] = 0.6
        
        return prefs

    def _infer_buying_behavior(self, keywords: List[Keyword], intents: Dict[str, int]) -> Dict[str, Any]:
        """Infer buying behavior from keyword intent distribution."""
        total = sum(intents.values()) or 1
        commercial_pct = (intents.get("commercial", 0) + intents.get("transactional", 0)) / total
        informational_pct = intents.get("informational", 0) / total
        
        return {
            "purchase_intent": "high" if commercial_pct > 0.4 else "medium" if commercial_pct > 0.2 else "low",
            "research_heavy": informational_pct > 0.6,
            "comparison_shopper": "vs" in " ".join(k.keyword for k in keywords),
            "review_dependent": "review" in " ".join(k.keyword for k in keywords),
            "price_sensitive": any(s in " ".join(k.keyword for k in keywords) for s in ["cheap", "budget", "affordable", "free", "discount"]),
            "brand_loyal": False,  # Hard to infer
            "impulse_buyer": commercial_pct > 0.5 and informational_pct < 0.3,
            "decision_timeline": "immediate" if commercial_pct > 0.5 else "weeks" if commercial_pct > 0.2 else "months",
        }

    def _extract_pain_points(self, keywords: List[Keyword]) -> List[str]:
        """Extract pain points from keyword patterns."""
        pain_signals = {
            "time": ["slow", "waste time", "time consuming", "takes forever", "manual"],
            "cost": ["expensive", "overpriced", "budget", "cheap alternative", "save money"],
            "complexity": ["complicated", "confusing", "difficult", "hard to", "steep learning curve"],
            "reliability": ["buggy", "crashes", "unreliable", "downtime", "broken", "error"],
            "features": ["missing", "lacks", "no integration", "limited", "can't do"],
            "support": ["no support", "bad support", "slow response", "no documentation"],
            "scaling": ["doesn't scale", "bottleneck", "performance", "slow at scale"],
        }
        
        kw_text = " ".join(k.keyword for k in keywords).lower()
        pains = []
        
        for category, signals in pain_signals.items():
            if any(s in kw_text for s in signals):
                pains.append(f"{category.capitalize()} issues")
        
        # Add specific pain points from questions
        for kw in keywords:
            for q in kw.questions:
                if any(w in q.lower() for w in ["problem", "issue", "error", "fail", "broken", "wrong", "difficult", "hard", "stuck"]):
                    pains.append(q[:100])
        
        return list(set(pains))[:10]

    def _extract_goals(self, keywords: List[Keyword]) -> List[str]:
        """Extract audience goals from keywords."""
        goal_signals = {
            "growth": ["grow", "scale", "increase", "boost", "multiply", "10x"],
            "efficiency": ["automate", "streamline", "optimize", "faster", "efficient", "productive"],
            "learning": ["learn", "master", "skill", "expert", "certification", "knowledge"],
            "income": ["money", "revenue", "profit", "income", "monetize", "passive income"],
            "health": ["health", "fitness", "wellness", "mental health", "stress", "anxiety"],
            "career": ["career", "job", "promotion", "hire", "freelance", "client"],
            "creative": ["create", "build", "launch", "write", "design", "produce"],
        }
        
        kw_text = " ".join(k.keyword for k in keywords).lower()
        goals = []
        
        for goal, signals in goal_signals.items():
            if any(s in kw_text for s in signals):
                goals.append(goal.capitalize())
        
        return goals

    def _extract_influence_factors(self, keywords: List[Keyword], competitors: List[Competitor]) -> List[str]:
        """Extract factors that influence audience decisions."""
        factors = [
            "Peer reviews and testimonials",
            "Expert recommendations",
            "Free trials / freemium access",
            "Price/value ratio",
            "Integration compatibility",
            "Community and support quality",
        ]
        
        kw_text = " ".join(k.keyword for k in keywords).lower()
        
        if "open source" in kw_text:
            factors.append("Open source / transparency")
        if "enterprise" in kw_text:
            factors.append("Security and compliance certifications")
        if "api" in kw_text:
            factors.append("Developer experience and documentation")
        
        # From competitors
        for comp in competitors:
            if MonetizationModel.AFFILIATE in comp.monetization:
                factors.append("Affiliate/creator recommendations")
            if comp.social_presence:
                factors.append("Social proof and influencer endorsements")
        
        return list(set(factors))

    # =========================================================================
    # Content Gap Analysis
    # =========================================================================

    def _find_content_gaps(
        self, 
        keywords: List[Keyword], 
        clusters: List[KeywordCluster], 
        competitors: List[Competitor]
    ) -> List[ContentGap]:
        """Identify content opportunities competitors miss."""
        gaps = []
        
        # Get all competitor-covered topics
        competitor_topics = set()
        for comp in competitors:
            competitor_topics.update(k.keyword.lower() for k in comp.top_keywords)
            competitor_topics.update(comp.content_strategy.get("topics_covered", []))
        
        # Find high-volume, low-competition keywords not covered
        for kw in keywords:
            if kw.keyword.lower() in competitor_topics:
                continue
            
            if kw.search_volume > 1000 and kw.difficulty < 50:
                # Check cluster gaps
                cluster_gaps = []
                for cluster in clusters:
                    if kw.cluster_id == cluster.id:
                        cluster_gaps = cluster.content_gaps
                        break
                
                opportunity = self._calculate_gap_opportunity(kw, competitor_topics, cluster_gaps)
                
                if opportunity > 40:
                    gap = ContentGap(
                        id=str(uuid.uuid4()),
                        topic=kw.keyword,
                        keywords=[kw],
                        search_volume=kw.search_volume,
                        competition_level=self._difficulty_to_competition(kw.difficulty),
                        competitor_coverage={},  # Not covered
                        opportunity_score=opportunity,
                        content_type=self._suggest_content_type(kw),
                        estimated_effort=self._estimate_effort(kw),
                        monetization_potential=self._suggest_monetization(kw),
                    )
                    gaps.append(gap)
        
        # Cluster-level gaps
        for cluster in clusters:
            if cluster.content_gaps:
                cluster_keywords = [k for k in keywords if k.cluster_id == cluster.id]
                if cluster_keywords:
                    total_vol = sum(k.search_volume for k in cluster_keywords)
                    avg_diff = sum(k.difficulty for k in cluster_keywords) / len(cluster_keywords)
                    
                    for gap_desc in cluster.content_gaps:
                        opportunity = min(100, (total_vol / 1000) * (100 - avg_diff) / 2)
                        
                        gap = ContentGap(
                            id=str(uuid.uuid4()),
                            topic=f"{cluster.name}: {gap_desc}",
                            keywords=cluster_keywords[:10],
                            search_volume=total_vol,
                            competition_level=self._difficulty_to_competition(avg_diff),
                            competitor_coverage={},
                            opportunity_score=opportunity,
                            content_type="comprehensive_guide",
                            estimated_effort="high",
                            monetization_potential=[MonetizationModel.AFFILIATE, MonetizationModel.COURSES],
                        )
                        gaps.append(gap)
        
        # Sort by opportunity score
        gaps.sort(key=lambda g: g.opportunity_score, reverse=True)
        return gaps[:50]

    def _calculate_gap_opportunity(
        self, 
        keyword: Keyword, 
        competitor_topics: set, 
        cluster_gaps: List[str]
    ) -> float:
        """Calculate opportunity score for a content gap."""
        score = 0.0
        
        # Volume factor (0-40)
        score += min(40, keyword.search_volume / 2500)
        
        # Low difficulty factor (0-30)
        score += max(0, 30 - keyword.difficulty * 0.3)
        
        # Trend factor (0-15)
        if keyword.trend_direction == TrendDirection.RISING:
            score += 15
        elif keyword.trend_direction == TrendDirection.STABLE:
            score += 5
        
        # Intent factor (0-15)
        if keyword.intent in ("commercial", "transactional"):
            score += 15
        elif keyword.intent == "informational":
            score += 10
        
        # Cluster gap bonus
        if cluster_gaps:
            score += 10
        
        return min(100, score)

    def _difficulty_to_competition(self, difficulty: float) -> CompetitionLevel:
        if difficulty < 20:
            return CompetitionLevel.VERY_LOW
        elif difficulty < 40:
            return CompetitionLevel.LOW
        elif difficulty < 60:
            return CompetitionLevel.MEDIUM
        elif difficulty < 80:
            return CompetitionLevel.HIGH
        return CompetitionLevel.VERY_HIGH

    def _suggest_content_type(self, keyword: Keyword) -> str:
        """Suggest best content type for a keyword."""
        if keyword.intent == "transactional":
            return "landing_page"
        elif keyword.intent == "commercial":
            return "comparison_review"
        elif "how to" in keyword.keyword.lower():
            return "tutorial_guide"
        elif "what is" in keyword.keyword.lower():
            return "explainer_article"
        elif "vs" in keyword.keyword.lower() or "compare" in keyword.keyword.lower():
            return "comparison_article"
        elif "best" in keyword.keyword.lower() or "top" in keyword.keyword.lower():
            return "listicle"
        elif keyword.questions:
            return "faq_article"
        else:
            return "comprehensive_guide"

    def _estimate_effort(self, keyword: Keyword) -> str:
        """Estimate content creation effort."""
        if keyword.search_volume > 10000:
            return "high"
        elif keyword.search_volume > 5000:
            return "medium"
        return "low"

    def _suggest_monetization(self, keyword: Keyword) -> List[MonetizationModel]:
        """Suggest monetization models for a keyword."""
        models = []
        
        if keyword.intent in ("commercial", "transactional"):
            models.extend([MonetizationModel.AFFILIATE, MonetizationModel.ADS])
        
        if "course" in keyword.keyword.lower() or "learn" in keyword.keyword.lower():
            models.append(MonetizationModel.COURSES)
        
        if "tool" in keyword.keyword.lower() or "software" in keyword.keyword.lower():
            models.extend([MonetizationModel.SAAS, MonetizationModel.AFFILIATE])
        
        if "service" in keyword.keyword.lower() or "agency" in keyword.keyword.lower():
            models.append(MonetizationModel.SERVICES)
        
        if "template" in keyword.keyword.lower() or "checklist" in keyword.keyword.lower():
            models.append(MonetizationModel.DIGITAL_PRODUCTS)
        
        return models if models else [MonetizationModel.AFFILIATE, MonetizationModel.ADS]

    # =========================================================================
    # Monetization Modeling
    # =========================================================================

    def _model_monetization(self, niche: Niche) -> List[MonetizationModel]:
        """Build monetization models for the niche."""
        models = []
        
        # Calculate total addressable traffic
        total_volume = sum(k.search_volume for k in niche.keywords)
        estimated_traffic = int(total_volume * 0.1)  # 10% CTR estimate
        
        # Affiliate model
        if any(k.intent in ("commercial", "transactional") for k in niche.keywords):
            models.append(MonetizationModel(
                id=str(uuid.uuid4()),
                niche=niche.name,
                model=MonetizationModel.AFFILIATE,
                estimated_monthly_revenue=estimated_traffic * 0.02 * 50,  # 2% conv, $50 avg
                confidence=0.7,
                traffic_required=estimated_traffic,
                conversion_rate=0.02,
                avg_order_value=50.0,
                setup_cost=100.0,
                ongoing_cost=50.0,
                time_to_revenue_weeks=4,
                scalability=0.8,
                risk_level=CompetitionLevel.LOW,
                requirements=["Content site", "Affiliate partnerships", "Traffic source"],
                benchmarks={"top_performers": 10000, "median": 500, "new_sites": 50},
            ))
        
        # Ads model
        if total_volume > 50000:
            models.append(MonetizationModel(
                id=str(uuid.uuid4()),
                niche=niche.name,
                model=MonetizationModel.ADS,
                estimated_monthly_revenue=estimated_traffic * 0.015,  # $15 RPM
                confidence=0.6,
                traffic_required=estimated_traffic,
                conversion_rate=0.015,
                avg_order_value=1.0,
                setup_cost=0.0,
                ongoing_cost=0.0,
                time_to_revenue_weeks=8,
                scalability=0.9,
                risk_level=CompetitionLevel.LOW,
                requirements=["High traffic volume", "Ad network approval", "Quality content"],
                benchmarks={"top_performers": 50000, "median": 200, "new_sites": 10},
            ))
        
        # Digital products
        if any("template" in k.keyword.lower() or "course" in k.keyword.lower() for k in niche.keywords):
            models.append(MonetizationModel(
                id=str(uuid.uuid4()),
                niche=niche.name,
                model=MonetizationModel.DIGITAL_PRODUCTS,
                estimated_monthly_revenue=estimated_traffic * 0.01 * 49,  # 1% conv, $49
                confidence=0.5,
                traffic_required=estimated_traffic // 2,
                conversion_rate=0.01,
                avg_order_value=49.0,
                setup_cost=500.0,
                ongoing_cost=20.0,
                time_to_revenue_weeks=12,
                scalability=1.0,
                risk_level=CompetitionLevel.MEDIUM,
                requirements=["Product creation", "Sales funnel", "Email list", "Payment processing"],
                benchmarks={"top_performers": 50000, "median": 1000, "new_sites": 100},
            ))
        
        # Courses
        if any("course" in k.keyword.lower() or "learn" in k.keyword.lower() or "training" in k.keyword.lower() for k in niche.keywords):
            models.append(MonetizationModel(
                id=str(uuid.uuid4()),
                niche=niche.name,
                model=MonetizationModel.COURSES,
                estimated_monthly_revenue=estimated_traffic * 0.005 * 297,  # 0.5% conv, $297
                confidence=0.4,
                traffic_required=estimated_traffic // 3,
                conversion_rate=0.005,
                avg_order_value=297.0,
                setup_cost=2000.0,
                ongoing_cost=100.0,
                time_to_revenue_weeks=16,
                scalability=0.9,
                risk_level=CompetitionLevel.HIGH,
                requirements=["Expertise", "Course platform", "Video production", "Marketing funnel", "Community"],
                benchmarks={"top_performers": 100000, "median": 2000, "new_sites": 0},
            ))
        
        # SaaS
        if any("tool" in k.keyword.lower() or "software" in k.keyword.lower() or "platform" in k.keyword.lower() for k in niche.keywords):
            models.append(MonetizationModel(
                id=str(uuid.uuid4()),
                niche=niche.name,
                model=MonetizationModel.SAAS,
                estimated_monthly_revenue=estimated_traffic * 0.003 * 29,  # 0.3% trial, $29/mo
                confidence=0.3,
                traffic_required=estimated_traffic,
                conversion_rate=0.003,
                avg_order_value=29.0,
                setup_cost=10000.0,
                ongoing_cost=500.0,
                time_to_revenue_weeks=24,
                scalability=1.0,
                risk_level=CompetitionLevel.VERY_HIGH,
                requirements=["Technical team", "Product development", "Infrastructure", "Support", "Security"],
                benchmarks={"top_performers": 1000000, "median": 5000, "new_sites": 0},
            ))
        
        # Services/Consulting
        models.append(MonetizationModel(
            id=str(uuid.uuid4()),
            niche=niche.name,
            model=MonetizationModel.SERVICES,
            estimated_monthly_revenue=estimated_traffic * 0.001 * 2000,  # 0.1% leads, $2k avg
            confidence=0.8,
            traffic_required=estimated_traffic // 10,
            conversion_rate=0.001,
            avg_order_value=2000.0,
            setup_cost=0.0,
            ongoing_cost=0.0,
            time_to_revenue_weeks=2,
            scalability=0.3,
            risk_level=CompetitionLevel.LOW,
            requirements=["Expertise", "Portfolio", "Proposal process", "Contract templates"],
            benchmarks={"top_performers": 50000, "median": 5000, "new_sites": 1000},
        ))
        
        # Sponsorship
        if niche.audience and any(niche.audience.platform_affinity.get(p, 0) > 0.5 for p in [PlatformAffinity.YOUTUBE, PlatformAffinity.NEWSLETTER, PlatformAffinity.PODCAST]):
            models.append(MonetizationModel(
                id=str(uuid.uuid4()),
                niche=niche.name,
                model=MonetizationModel.SPONSORSHIP,
                estimated_monthly_revenue=estimated_traffic * 0.0005 * 1000,  # 0.05% sponsorship rate
                confidence=0.4,
                traffic_required=estimated_traffic // 2,
                conversion_rate=0.0005,
                avg_order_value=1000.0,
                setup_cost=0.0,
                ongoing_cost=0.0,
                time_to_revenue_weeks=12,
                scalability=0.7,
                risk_level=CompetitionLevel.MEDIUM,
                requirements=["Audience platform", "Engagement metrics", "Media kit", "Outreach process"],
                benchmarks={"top_performers": 100000, "median": 1000, "new_sites": 0},
            ))
        
        return models

    # =========================================================================
    # Niche Scoring Algorithm
    # =========================================================================

    def _score_niche(self, niche: Niche) -> NicheScore:
        """Calculate comprehensive niche opportunity score."""
        score_id = str(uuid.uuid4())
        
        # 1. Opportunity Score (0-100) - Market size + growth + gaps
        opportunity = self._calculate_opportunity_score(niche)
        
        # 2. Difficulty Score (0-100) - Competition + keyword difficulty + barriers
        difficulty = self._calculate_difficulty_score(niche)
        
        # 3. Saturation Score (0-100) - How crowded the market is
        saturation = self._calculate_saturation_score(niche)
        
        # 4. Longevity Score (0-100) - Long-term viability
        longevity = self._calculate_longevity_score(niche)
        
        # 5. Trend Score (-100 to 100) - Market trajectory
        trend = self._calculate_trend_score(niche)
        
        # 6. Monetization Score (0-100) - Revenue potential
        monetization = self._calculate_monetization_score(niche)
        
        # 7. Audience Score (0-100) - Audience quality and size
        audience = self._calculate_audience_score(niche)
        
        # 8. Content Gap Score (0-100) - Content opportunity
        content_gap = self._calculate_content_gap_score(niche)
        
        # 9. Competitor Score (0-100) - Competitive landscape favorability
        competitor = self._calculate_competitor_score(niche)
        
        # Composite weighted score
        weights = {
            "opportunity": 0.20,
            "difficulty": -0.15,  # Negative weight
            "saturation": -0.10,  # Negative weight
            "longevity": 0.15,
            "trend": 0.10,
            "monetization": 0.15,
            "audience": 0.10,
            "content_gap": 0.10,
            "competitor": 0.05,
        }
        
        composite = (
            opportunity * weights["opportunity"] +
            (100 - difficulty) * abs(weights["difficulty"]) +
            (100 - saturation) * abs(weights["saturation"]) +
            longevity * weights["longevity"] +
            ((trend + 100) / 2) * weights["trend"] +  # Normalize trend to 0-100
            monetization * weights["monetization"] +
            audience * weights["audience"] +
            content_gap * weights["content_gap"] +
            competitor * weights["competitor"]
        )
        
        composite = max(0, min(100, composite))
        
        breakdown = {
            "opportunity": {"score": opportunity, "weight": weights["opportunity"], "contribution": opportunity * weights["opportunity"]},
            "difficulty": {"score": difficulty, "weight": weights["difficulty"], "contribution": (100 - difficulty) * abs(weights["difficulty"])},
            "saturation": {"score": saturation, "weight": weights["saturation"], "contribution": (100 - saturation) * abs(weights["saturation"])},
            "longevity": {"score": longevity, "weight": weights["longevity"], "contribution": longevity * weights["longevity"]},
            "trend": {"score": trend, "weight": weights["trend"], "contribution": ((trend + 100) / 2) * weights["trend"]},
            "monetization": {"score": monetization, "weight": weights["monetization"], "contribution": monetization * weights["monetization"]},
            "audience": {"score": audience, "weight": weights["audience"], "contribution": audience * weights["audience"]},
            "content_gap": {"score": content_gap, "weight": weights["content_gap"], "contribution": content_gap * weights["content_gap"]},
            "competitor": {"score": competitor, "weight": weights["competitor"], "contribution": competitor * weights["competitor"]},
        }
        
        factors = {
            "total_keywords": len(niche.keywords),
            "total_clusters": len(niche.clusters),
            "total_competitors": len(niche.competitors),
            "total_gaps": len(niche.content_gaps),
            "total_monetization_models": len(niche.monetization_models),
            "avg_keyword_difficulty": sum(k.difficulty for k in niche.keywords) / len(niche.keywords) if niche.keywords else 0,
            "avg_search_volume": sum(k.search_volume for k in niche.keywords) / len(niche.keywords) if niche.keywords else 0,
            "rising_keywords_pct": len([k for k in niche.keywords if k.trend_direction == TrendDirection.RISING]) / len(niche.keywords) * 100 if niche.keywords else 0,
        }
        
        return NicheScore(
            id=score_id,
            niche=niche.name,
            opportunity_score=opportunity,
            difficulty_score=difficulty,
            saturation_score=saturation,
            longevity_score=longevity,
            trend_score=trend,
            monetization_score=monetization,
            audience_score=audience,
            content_gap_score=content_gap,
            competitor_score=competitor,
            composite_score=composite,
            factors=factors,
            breakdown=breakdown,
        )

    def _calculate_opportunity_score(self, niche: Niche) -> float:
        """Market size + growth potential + content gaps."""
        score = 0.0
        
        # Total search volume (0-40)
        total_vol = sum(k.search_volume for k in niche.keywords)
        score += min(40, total_vol / 50000)
        
        # Number of keyword clusters (0-20)
        score += min(20, len(niche.clusters) * 2)
        
        # Content gaps count (0-20)
        score += min(20, len(niche.content_gaps) * 2)
        
        # Rising trend keywords (0-20)
        rising = len([k for k in niche.keywords if k.trend_direction == TrendDirection.RISING])
        score += min(20, rising * 2)
        
        return min(100, score)

    def _calculate_difficulty_score(self, niche: Niche) -> float:
        """Competition difficulty + keyword difficulty + entry barriers."""
        score = 0.0
        
        # Average keyword difficulty (0-40)
        if niche.keywords:
            avg_diff = sum(k.difficulty for k in niche.keywords) / len(niche.keywords)
            score += avg_diff * 0.4
        
        # Number of strong competitors (0-30)
        strong_comps = len([c for c in niche.competitors if c.authority_score > 70])
        score += min(30, strong_comps * 5)
        
        # Competitor content velocity (0-20)
        if niche.competitors:
            avg_velocity = sum(c.content_velocity for c in niche.competitors) / len(niche.competitors)
            score += min(20, avg_velocity)
        
        # Barriers to entry (0-10)
        # High CPC = high commercial competition
        if niche.keywords:
            avg_cpc = sum(k.cpc for k in niche.keywords) / len(niche.keywords)
            score += min(10, avg_cpc)
        
        return min(100, score)

    def _calculate_saturation_score(self, niche: Niche) -> float:
        """How saturated/crowded the market is."""
        score = 0.0
        
        # Competitor count (0-40)
        score += min(40, len(niche.competitors) * 4)
        
        # Keyword competition avg (0-30)
        if niche.keywords:
            avg_comp = sum(k.competition for k in niche.keywords) / len(niche.keywords)
            score += avg_comp * 30
        
        # Content coverage - how many keywords have competitors (0-30)
        if niche.keywords:
            covered = len([k for k in niche.keywords if k.competition > 0.5])
            coverage_pct = covered / len(niche.keywords)
            score += coverage_pct * 30
        
        return min(100, score)

    def _calculate_longevity_score(self, niche: Niche) -> float:
        """Long-term viability of the niche."""
        score = 50.0  # Base
        
        # Evergreen vs trending keywords
        if niche.keywords:
            evergreen = len([k for k in niche.keywords if k.trend_direction == TrendDirection.STABLE])
            trending = len([k for k in niche.keywords if k.trend_direction == TrendDirection.RISING])
            declining = len([k for k in niche.keywords if k.trend_direction == TrendDirection.DECLINING])
            
            total = len(niche.keywords)
            if total > 0:
                score += (evergreen / total) * 30
                score += (trending / total) * 10
                score -= (declining / total) * 20
        
        # Monetization diversity (0-20)
        model_types = set(m.model for m in niche.monetization_models)
        score += min(20, len(model_types) * 3)
        
        # Audience stability indicators
        if niche.audience:
            if "career_focused" in niche.audience.psychographics.get("lifestyle", []):
                score += 10
            if "efficiency" in niche.audience.psychographics.get("values", []):
                score += 10
        
        return max(0, min(100, score))

    def _calculate_trend_score(self, niche: Niche) -> float:
        """Market trajectory (-100 to 100)."""
        if not niche.keywords:
            return 0.0
        
        trend_scores = [k.trend_score for k in niche.keywords]
        avg_trend = sum(trend_scores) / len(trend_scores)
        
        # Weight by search volume
        weighted_trend = sum(k.trend_score * k.search_volume for k in niche.keywords)
        total_vol = sum(k.search_volume for k in niche.keywords)
        if total_vol > 0:
            weighted_trend /= total_vol
        else:
            weighted_trend = avg_trend
        
        return weighted_trend * 100  # Scale to -100 to 100

    def _calculate_monetization_score(self, niche: Niche) -> float:
        """Revenue potential score."""
        if not niche.monetization_models:
            return 0.0
        
        # Best model revenue potential
        max_revenue = max(m.estimated_monthly_revenue for m in niche.monetization_models)
        revenue_score = min(50, max_revenue / 200)  # $10k/mo = 50 points
        
        # Model diversity
        diversity_score = min(20, len(niche.monetization_models) * 3)
        
        # Average confidence
        avg_conf = sum(m.confidence for m in niche.monetization_models) / len(niche.monetization_models)
        confidence_score = avg_conf * 30
        
        return min(100, revenue_score + diversity_score + confidence_score)

    def _calculate_audience_score(self, niche: Niche) -> float:
        """Audience quality and size."""
        if not niche.audience:
            return 30.0
        
        score = 0.0
        
        # Platform diversity (0-30)
        active_platforms = sum(1 for v in niche.audience.platform_affinity.values() if v > 0.3)
        score += min(30, active_platforms * 5)
        
        # Platform affinity strength (0-30)
        avg_affinity = sum(niche.audience.platform_affinity.values()) / len(PlatformAffinity)
        score += avg_affinity * 30
        
        # Buying intent (0-20)
        intent = niche.audience.buying_behavior.get("purchase_intent", "low")
        if intent == "high":
            score += 20
        elif intent == "medium":
            score += 10
        
        # Pain points count (0-20) - more pains = more problems to solve
        score += min(20, len(niche.audience.pain_points) * 2)
        
        return min(100, score)

    def _calculate_content_gap_score(self, niche: Niche) -> float:
        """Content opportunity score."""
        if not niche.content_gaps:
            return 0.0
        
        # Top gap opportunity
        top_gap = max(g.opportunity_score for g in niche.content_gaps)
        
        # Gap count
        count_score = min(30, len(niche.content_gaps) * 2)
        
        # Average opportunity
        avg_opp = sum(g.opportunity_score for g in niche.content_gaps) / len(niche.content_gaps)
        
        return min(100, (top_gap * 0.5) + count_score + (avg_opp * 0.2))

    def _calculate_competitor_score(self, niche: Niche) -> float:
        """Competitive landscape favorability (lower competition = higher score)."""
        if not niche.competitors:
            return 80.0  # No competitors = good opportunity
        
        score = 100.0
        
        # Penalize for strong competitors
        for comp in niche.competitors:
            if comp.authority_score > 80:
                score -= 10
            elif comp.authority_score > 60:
                score -= 5
            elif comp.authority_score > 40:
                score -= 2
        
        # Penalize for high content velocity
        for comp in niche.competitors:
            if comp.content_velocity > 10:
                score -= 5
            elif comp.content_velocity > 5:
                score -= 2
        
        return max(0, score)

    # =========================================================================
    # Database Operations
    # =========================================================================

    def _save_niche(self, niche: Niche):
        """Save niche and all related data to database."""
        with self.db.transaction() as conn:
            # Save niche
            conn.execute("""
                INSERT OR REPLACE INTO niches (id, name, description, status, data, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                niche.id, niche.name, niche.description, niche.status,
                json.dumps({}), niche.created_at, niche.updated_at,
            ))
            
            # Save keywords
            for kw in niche.keywords:
                conn.execute("""
                    INSERT OR REPLACE INTO keywords (
                        id, niche_id, keyword, search_volume, difficulty, cpc, competition,
                        trend_direction, trend_score, related_keywords, questions, intent,
                        cluster_id, authority_score, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    str(uuid.uuid4()), niche.id, kw.keyword, kw.search_volume,
                    kw.difficulty, kw.cpc, kw.competition,
                    kw.trend_direction.value, kw.trend_score,
                    json.dumps(kw.related_keywords), json.dumps(kw.questions),
                    kw.intent, kw.cluster_id, kw.authority_score,
                    kw.created_at, kw.updated_at,
                ))
            
            # Save clusters
            for cluster in niche.clusters:
                conn.execute("""
                    INSERT OR REPLACE INTO keyword_clusters (
                        id, niche_id, name, keywords, total_volume, avg_difficulty,
                        topic_authority, content_gaps, competitors, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    cluster.id, niche.id, cluster.name,
                    json.dumps([k.keyword for k in cluster.keywords]),
                    cluster.total_volume, cluster.avg_difficulty,
                    cluster.topic_authority,
                    json.dumps(cluster.content_gaps),
                    json.dumps(cluster.competitors),
                    cluster.created_at,
                ))
            
            # Save competitors
            for comp in niche.competitors:
                conn.execute("""
                    INSERT OR REPLACE INTO competitors (
                        id, niche_id, domain, name, niche, estimated_traffic,
                        traffic_trend, top_keywords, content_strategy, backlink_profile,
                        social_presence, monetization, authority_score, content_velocity,
                        gaps, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    comp.id, niche.id, comp.domain, comp.name, comp.niche,
                    comp.estimated_traffic, comp.traffic_trend.value,
                    json.dumps([k.keyword for k in comp.top_keywords]),
                    json.dumps(comp.content_strategy),
                    json.dumps(comp.backlink_profile),
                    json.dumps({p.value: d for p, d in comp.social_presence.items()}),
                    json.dumps([m.value for m in comp.monetization]),
                    comp.authority_score, comp.content_velocity,
                    json.dumps(comp.gaps), comp.created_at, comp.updated_at,
                ))
            
            # Save audience
            if niche.audience:
                conn.execute("""
                    INSERT OR REPLACE INTO audience_profiles (
                        id, niche_id, niche, demographics, psychographics,
                        platform_affinity, content_preferences, buying_behavior,
                        pain_points, goals, influence_factors, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    niche.audience.id, niche.id, niche.audience.niche,
                    json.dumps(niche.audience.demographics),
                    json.dumps(niche.audience.psychographics),
                    json.dumps({p.value: v for p, v in niche.audience.platform_affinity.items()}),
                    json.dumps(niche.audience.content_preferences),
                    json.dumps(niche.audience.buying_behavior),
                    json.dumps(niche.audience.pain_points),
                    json.dumps(niche.audience.goals),
                    json.dumps(niche.audience.influence_factors),
                    niche.audience.created_at, niche.audience.updated_at,
                ))
            
            # Save content gaps
            for gap in niche.content_gaps:
                conn.execute("""
                    INSERT OR REPLACE INTO content_gaps (
                        id, niche_id, topic, keywords, search_volume,
                        competition_level, competitor_coverage, opportunity_score,
                        content_type, estimated_effort, monetization_potential, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    gap.id, niche.id, gap.topic,
                    json.dumps([k.keyword for k in gap.keywords]),
                    gap.search_volume, gap.competition_level.value,
                    json.dumps(gap.competitor_coverage),
                    gap.opportunity_score, gap.content_type,
                    gap.estimated_effort,
                    json.dumps([m.value for m in gap.monetization_potential]),
                    gap.created_at,
                ))
            
            # Save monetization models
            for model in niche.monetization_models:
                conn.execute("""
                    INSERT OR REPLACE INTO monetization_models (
                        id, niche_id, niche, model, estimated_monthly_revenue,
                        confidence, traffic_required, conversion_rate, avg_order_value,
                        setup_cost, ongoing_cost, time_to_revenue_weeks,
                        scalability, risk_level, requirements, benchmarks, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    model.id, niche.id, model.niche, model.model.value,
                    model.estimated_monthly_revenue, model.confidence,
                    model.traffic_required, model.conversion_rate,
                    model.avg_order_value, model.setup_cost, model.ongoing_cost,
                    model.time_to_revenue_weeks, model.scalability,
                    model.risk_level.value, json.dumps(model.requirements),
                    json.dumps(model.benchmarks), model.created_at,
                ))
            
            # Save score
            if niche.score:
                conn.execute("""
                    INSERT OR REPLACE INTO niche_scores (
                        id, niche_id, niche, opportunity_score, difficulty_score,
                        saturation_score, longevity_score, trend_score,
                        monetization_score, audience_score, content_gap_score,
                        competitor_score, composite_score, ranking,
                        factors, breakdown, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    niche.score.id, niche.id, niche.score.niche,
                    niche.score.opportunity_score, niche.score.difficulty_score,
                    niche.score.saturation_score, niche.score.longevity_score,
                    niche.score.trend_score, niche.score.monetization_score,
                    niche.score.audience_score, niche.score.content_gap_score,
                    niche.score.competitor_score, niche.score.composite_score,
                    niche.score.ranking, json.dumps(niche.score.factors),
                    json.dumps(niche.score.breakdown),
                    niche.score.created_at, niche.score.updated_at,
                ))

    def _load_niche(self, niche_id: str) -> Optional[Niche]:
        """Load niche with all related data from database."""
        row = self.db.fetchone("SELECT * FROM niches WHERE id = ?", (niche_id,))
        if not row:
            return None
        
        niche = Niche(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        
        # Load keywords
        kw_rows = self.db.fetchall("SELECT * FROM keywords WHERE niche_id = ?", (niche_id,))
        niche.keywords = [self._row_to_keyword(r) for r in kw_rows]
        
        # Load clusters
        cl_rows = self.db.fetchall("SELECT * FROM keyword_clusters WHERE niche_id = ?", (niche_id,))
        niche.clusters = [self._row_to_cluster(r, niche.keywords) for r in cl_rows]
        
        # Load competitors
        cp_rows = self.db.fetchall("SELECT * FROM competitors WHERE niche_id = ?", (niche_id,))
        niche.competitors = [self._row_to_competitor(r, niche.keywords) for r in cp_rows]
        
        # Load audience
        aud_row = self.db.fetchone("SELECT * FROM audience_profiles WHERE niche_id = ?", (niche_id,))
        if aud_row:
            niche.audience = self._row_to_audience(aud_row)
        
        # Load content gaps
        gap_rows = self.db.fetchall("SELECT * FROM content_gaps WHERE niche_id = ?", (niche_id,))
        niche.content_gaps = [self._row_to_content_gap(r, niche.keywords) for r in gap_rows]
        
        # Load monetization
        mon_rows = self.db.fetchall("SELECT * FROM monetization_models WHERE niche_id = ?", (niche_id,))
        niche.monetization_models = [self._row_to_monetization(r) for r in mon_rows]
        
        # Load score
        sc_row = self.db.fetchone("SELECT * FROM niche_scores WHERE niche_id = ?", (niche_id,))
        if sc_row:
            niche.score = self._row_to_score(sc_row)
        
        return niche

    def _row_to_keyword(self, row) -> Keyword:
        return Keyword(
            keyword=row["keyword"],
            search_volume=row["search_volume"],
            difficulty=row["difficulty"],
            cpc=row["cpc"],
            competition=row["competition"],
            trend_direction=TrendDirection(row["trend_direction"]),
            trend_score=row["trend_score"],
            related_keywords=json.loads(row["related_keywords"]),
            questions=json.loads(row["questions"]),
            intent=row["intent"],
            cluster_id=row["cluster_id"],
            authority_score=row["authority_score"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_cluster(self, row, keywords: List[Keyword]) -> KeywordCluster:
        kw_map = {k.keyword: k for k in keywords}
        cluster_keywords = [kw_map[name] for name in json.loads(row["keywords"]) if name in kw_map]
        return KeywordCluster(
            id=row["id"],
            name=row["name"],
            keywords=cluster_keywords,
            total_volume=row["total_volume"],
            avg_difficulty=row["avg_difficulty"],
            topic_authority=row["topic_authority"],
            content_gaps=json.loads(row["content_gaps"]),
            competitors=json.loads(row["competitors"]),
            created_at=row["created_at"],
        )

    def _row_to_competitor(self, row, keywords: List[Keyword]) -> Competitor:
        kw_map = {k.keyword: k for k in keywords}
        top_keywords = [kw_map[name] for name in json.loads(row["top_keywords"]) if name in kw_map]
        
        social = {}
        for p_str, data in json.loads(row["social_presence"]).items():
            try:
                social[PlatformAffinity(p_str)] = data
            except ValueError:
                pass
        
        return Competitor(
            id=row["id"],
            domain=row["domain"],
            name=row["name"],
            niche=row["niche"],
            estimated_traffic=row["estimated_traffic"],
            traffic_trend=TrendDirection(row["traffic_trend"]),
            top_keywords=top_keywords,
            content_strategy=json.loads(row["content_strategy"]),
            backlink_profile=json.loads(row["backlink_profile"]),
            social_presence=social,
            monetization=[MonetizationModel(m) for m in json.loads(row["monetization"])],
            authority_score=row["authority_score"],
            content_velocity=row["content_velocity"],
            gaps=json.loads(row["gaps"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_audience(self, row) -> AudienceProfile:
        return AudienceProfile(
            id=row["id"],
            niche=row["niche"],
            demographics=json.loads(row["demographics"]),
            psychographics=json.loads(row["psychographics"]),
            platform_affinity={PlatformAffinity(p): v for p, v in json.loads(row["platform_affinity"]).items()},
            content_preferences=json.loads(row["content_preferences"]),
            buying_behavior=json.loads(row["buying_behavior"]),
            pain_points=json.loads(row["pain_points"]),
            goals=json.loads(row["goals"]),
            influence_factors=json.loads(row["influence_factors"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_content_gap(self, row, keywords: List[Keyword]) -> ContentGap:
        kw_map = {k.keyword: k for k in keywords}
        gap_keywords = [kw_map[name] for name in json.loads(row["keywords"]) if name in kw_map]
        return ContentGap(
            id=row["id"],
            topic=row["topic"],
            keywords=gap_keywords,
            search_volume=row["search_volume"],
            competition_level=CompetitionLevel(row["competition_level"]),
            competitor_coverage=json.loads(row["competitor_coverage"]),
            opportunity_score=row["opportunity_score"],
            content_type=row["content_type"],
            estimated_effort=row["estimated_effort"],
            monetization_potential=[MonetizationModel(m) for m in json.loads(row["monetization_potential"])],
            created_at=row["created_at"],
        )

    def _row_to_monetization(self, row) -> MonetizationModel:
        return MonetizationModel(
            id=row["id"],
            niche=row["niche"],
            model=MonetizationModel(row["model"]),
            estimated_monthly_revenue=row["estimated_monthly_revenue"],
            confidence=row["confidence"],
            traffic_required=row["traffic_required"],
            conversion_rate=row["conversion_rate"],
            avg_order_value=row["avg_order_value"],
            setup_cost=row["setup_cost"],
            ongoing_cost=row["ongoing_cost"],
            time_to_revenue_weeks=row["time_to_revenue_weeks"],
            scalability=row["scalability"],
            risk_level=CompetitionLevel(row["risk_level"]),
            requirements=json.loads(row["requirements"]),
            benchmarks=json.loads(row["benchmarks"]),
            created_at=row["created_at"],
        )

    def _row_to_score(self, row) -> NicheScore:
        return NicheScore(
            id=row["id"],
            niche=row["niche"],
            opportunity_score=row["opportunity_score"],
            difficulty_score=row["difficulty_score"],
            saturation_score=row["saturation_score"],
            longevity_score=row["longevity_score"],
            trend_score=row["trend_score"],
            monetization_score=row["monetization_score"],
            audience_score=row["audience_score"],
            content_gap_score=row["content_gap_score"],
            competitor_score=row["competitor_score"],
            composite_score=row["composite_score"],
            ranking=row["ranking"],
            factors=json.loads(row["factors"]),
            breakdown=json.loads(row["breakdown"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _generate_niche_name(self, keywords: List[str]) -> str:
        """Generate a niche name from seed keywords."""
        if not keywords:
            return "Unknown Niche"
        
        # Find common theme
        word_counts = defaultdict(int)
        for kw in keywords:
            for word in kw.lower().split():
                if len(word) > 3:
                    word_counts[word] += 1
        
        if word_counts:
            top_word = max(word_counts, key=word_counts.get)
            return top_word.title() + " Niche"
        
        return keywords[0].title() + " Niche"

    # =========================================================================
    # Public Query Methods
    # =========================================================================

    def list_niches(self, status: Optional[str] = None) -> List[Niche]:
        """List all discovered niches."""
        query = "SELECT id FROM niches"
        params = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY updated_at DESC"
        
        rows = self.db.fetchall(query, tuple(params))
        return [self._load_niche(r["id"]) for r in rows if self._load_niche(r["id"])]

    def get_top_niches(self, limit: int = 10, min_score: float = 0) -> List[Tuple[Niche, NicheScore]]:
        """Get top-scoring niches."""
        query = """
            SELECT n.id, ns.composite_score 
            FROM niches n
            JOIN niche_scores ns ON n.id = ns.niche_id
            WHERE ns.composite_score >= ?
            ORDER BY ns.composite_score DESC
            LIMIT ?
        """
        rows = self.db.fetchall(query, (min_score, limit))
        results = []
        for row in rows:
            niche = self._load_niche(row["id"])
            if niche and niche.score:
                results.append((niche, niche.score))
        return results

    def get_niche_report(self, niche_id: str) -> Dict[str, Any]:
        """Generate comprehensive niche analysis report."""
        niche = self._load_niche(niche_id)
        if not niche:
            raise ValueError(f"Niche {niche_id} not found")
        
        return {
            "niche": {
                "id": niche.id,
                "name": niche.name,
                "description": niche.description,
                "status": niche.status,
            },
            "keywords": {
                "total": len(niche.keywords),
                "by_intent": self._count_by_intent(niche.keywords),
                "by_trend": self._count_by_trend(niche.keywords),
                "top_volume": sorted(niche.keywords, key=lambda k: k.search_volume, reverse=True)[:10],
                "top_opportunity": sorted(niche.keywords, key=lambda k: k.authority_score, reverse=True)[:10],
            },
            "clusters": [
                {
                    "name": c.name,
                    "keywords": len(c.keywords),
                    "volume": c.total_volume,
                    "difficulty": c.avg_difficulty,
                    "authority": c.topic_authority,
                    "gaps": c.content_gaps,
                }
                for c in niche.clusters
            ],
            "competitors": [
                {
                    "domain": c.domain,
                    "traffic": c.estimated_traffic,
                    "authority": c.authority_score,
                    "velocity": c.content_velocity,
                    "monetization": [m.value for m in c.monetization],
                    "gaps": c.gaps,
                }
                for c in niche.competitors
            ],
            "audience": {
                "demographics": niche.audience.demographics if niche.audience else {},
                "psychographics": niche.audience.psychographics if niche.audience else {},
                "platform_affinity": {p.value: v for p, v in niche.audience.platform_affinity.items()} if niche.audience else {},
                "content_preferences": niche.audience.content_preferences if niche.audience else {},
                "buying_behavior": niche.audience.buying_behavior if niche.audience else {},
                "pain_points": niche.audience.pain_points if niche.audience else [],
                "goals": niche.audience.goals if niche.audience else [],
            } if niche.audience else {},
            "content_gaps": [
                {
                    "topic": g.topic,
                    "volume": g.search_volume,
                    "competition": g.competition_level.value,
                    "opportunity": g.opportunity_score,
                    "type": g.content_type,
                    "effort": g.estimated_effort,
                    "monetization": [m.value for m in g.monetization_potential],
                }
                for g in niche.content_gaps[:20]
            ],
            "monetization": [
                {
                    "model": m.model.value,
                    "monthly_revenue": m.estimated_monthly_revenue,
                    "confidence": m.confidence,
                    "traffic_needed": m.traffic_required,
                    "setup_cost": m.setup_cost,
                    "time_to_revenue": m.time_to_revenue_weeks,
                    "scalability": m.scalability,
                    "risk": m.risk_level.value,
                }
                for m in niche.monetization_models
            ],
            "score": {
                "composite": niche.score.composite_score if niche.score else 0,
                "opportunity": niche.score.opportunity_score if niche.score else 0,
                "difficulty": niche.score.difficulty_score if niche.score else 0,
                "saturation": niche.score.saturation_score if niche.score else 0,
                "longevity": niche.score.longevity_score if niche.score else 0,
                "trend": niche.score.trend_score if niche.score else 0,
                "monetization": niche.score.monetization_score if niche.score else 0,
                "audience": niche.score.audience_score if niche.score else 0,
                "content_gap": niche.score.content_gap_score if niche.score else 0,
                "competitor": niche.score.competitor_score if niche.score else 0,
                "breakdown": niche.score.breakdown if niche.score else {},
                "factors": niche.score.factors if niche.score else {},
            } if niche.score else {},
        }

    def _count_by_intent(self, keywords: List[Keyword]) -> Dict[str, int]:
        counts = defaultdict(int)
        for k in keywords:
            counts[k.intent] += 1
        return dict(counts)

    def _count_by_trend(self, keywords: List[Keyword]) -> Dict[str, int]:
        counts = defaultdict(int)
        for k in keywords:
            counts[k.trend_direction.value] += 1
        return dict(counts)


# =========================================================================
# Module Exports
# =========================================================================

__all__ = [
    "NicheDiscoveryEngine",
    "Niche",
    "Keyword",
    "KeywordCluster",
    "Competitor",
    "AudienceProfile",
    "ContentGap",
    "MonetizationModel",
    "NicheScore",
    "TrendDirection",
    "CompetitionLevel",
    "MonetizationModel",
    "PlatformAffinity",
]