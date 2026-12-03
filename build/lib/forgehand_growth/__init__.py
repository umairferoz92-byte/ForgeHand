#!/usr/bin/env python3
"""
Forgehand Growth Engine - Build → Test → Grow
Manages social media accounts, campaigns, and niche-specific growth strategies.
"""

from .growth_engine import GrowthEngine, GrowthGoal, GrowthStatus
from .social_accounts import SocialAccountManager, SocialPlatform, AccountCredentials
from .campaigns import CampaignManager, Campaign, CampaignType, CampaignStatus
from .niche_strategies import NicheStrategyEngine, NicheType, StrategyPlan
from .analytics import AnalyticsManager, AnalyticsPlatform, Event, AnalyticsProvider
from .security import SecurityAuditor, VulnerabilityReport, Severity, ScanType, Vulnerability
from .developer import (
    DeveloperAgent, 
    Project, 
    ProjectType, 
    TechStack, 
    DevTask, 
    TaskStatus,
    TemplateEngine,
    CodeGenerator,
)

__all__ = [
    "GrowthEngine",
    "GrowthGoal",
    "GrowthStatus",
    "SocialAccountManager",
    "SocialPlatform",
    "AccountCredentials",
    "CampaignManager",
    "Campaign",
    "CampaignType",
    "CampaignStatus",
    "NicheStrategyEngine",
    "NicheType",
    "StrategyPlan",
    "AnalyticsManager",
    "AnalyticsPlatform",
    "Event",
    "AnalyticsProvider",
    "SecurityAuditor",
    "VulnerabilityReport",
    "Severity",
    "ScanType",
    "Vulnerability",
    "DeveloperAgent",
    "Project",
    "ProjectType",
    "TechStack",
    "DevTask",
    "TaskStatus",
    "TemplateEngine",
    "CodeGenerator",
]

__version__ = "0.1.0"