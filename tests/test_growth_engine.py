"""Tests for forgehand_growth package."""

import pytest

from forgehand_growth import (
    GrowthEngine,
    GrowthGoal,
    GrowthStatus,
    NicheStrategyEngine,
    NicheType,
    StrategyPlan,
)
from forgehand_growth.growth_engine import GrowthEngine as _GE  # noqa: F401
from forgehand_warden.db import Database, DatabaseConfig


# --- imports ----------------------------------------------------------------


def test_all_exports_importable():
    import forgehand_growth

    assert forgehand_growth.__version__ == "0.1.0"
    assert forgehand_growth.GrowthEngine is not None
    assert forgehand_growth.NicheStrategyEngine is not None
    assert forgehand_growth.AnalyticsManager is not None
    assert forgehand_growth.SecurityAuditor is not None
    assert forgehand_growth.DeveloperAgent is not None
    assert forgehand_growth.CampaignManager is not None
    assert forgehand_growth.SocialAccountManager is not None


# --- GrowthEngine construction & sub-properties -----------------------------


def test_engine_constructs(engine):
    assert engine.db is not None
    assert engine.policy is not None
    assert engine.audit is not None
    assert engine.goal_engine is not None


def test_all_sub_properties_resolve(engine):
    expected = {
        "social": "SocialAccountManager",
        "campaigns": "CampaignManager",
        "niche": "NicheStrategyEngine",
        "analytics": "AnalyticsManager",
        "security": "SecurityAuditor",
        "developer": "DeveloperAgent",
    }
    for name, class_name in expected.items():
        obj = getattr(engine, name)
        assert type(obj).__name__ == class_name, f"{name} resolved to {type(obj).__name__}"


def test_engine_status_enum():
    assert GrowthStatus.PLANNING.value == "planning"
    assert GrowthStatus.COMPLETED.value == "completed"


# --- niche strategies -------------------------------------------------------


def test_all_niche_strategies_load(engine):
    for niche in NicheType:
        strategy = engine.niche.get_strategy_by_niche(niche)
        assert strategy is not None, f"missing strategy for {niche.value}"
        assert strategy.niche_type == niche


def test_get_strategy_by_niche_returns_strategy(engine):
    strategy = engine.niche.get_strategy_by_niche(NicheType.SAAS)
    assert strategy is not None
    assert strategy.name


def test_strategy_invalid_niche_raises(engine):
    with pytest.raises(ValueError):
        engine.niche.get_strategy_by_niche("not-a-niche")


# --- GrowthGoal -------------------------------------------------------------


def test_growth_goal_defaults():
    goal = GrowthGoal()
    assert goal.id
    assert goal.name == ""
    assert goal.niche == "general"
    assert goal.status == GrowthStatus.PLANNING
    assert goal.target_platforms == []
    assert goal.kpis == {}
    assert goal.budget_usd == 0.0


def test_growth_goal_custom():
    goal = GrowthGoal(
        id="g1",
        niche=NicheType.SAAS.value,
        name="SaaS Launch",
        target_platforms=["linkedin", "twitter"],
        budget_usd=5000.0,
        kpis={"cac": 500.0, "ltv": 5000.0},
    )
    assert goal.id == "g1"
    assert goal.niche == NicheType.SAAS.value
    assert goal.budget_usd == 5000.0
    assert goal.kpis == {"cac": 500.0, "ltv": 5000.0}


# --- end-to-end plan generation --------------------------------------------


def test_generate_execution_plan_saas(engine):
    strategy = engine.niche.get_strategy_by_niche(NicheType.SAAS)
    assert strategy is not None

    goal = GrowthGoal(
        niche=NicheType.SAAS.value,
        name="SaaS Launch",
        target_platforms=["linkedin", "twitter"],
        budget_usd=5000.0,
        kpis={"cac": 500.0, "ltv": 5000.0},
    )

    plan = engine.niche.generate_execution_plan(goal, strategy, budget_usd=5000.0)
    assert isinstance(plan, StrategyPlan)
    assert len(plan.tactics) > 0
    assert len(plan.milestones) > 0


def test_generate_execution_plan_all_niches(engine):
    for niche in NicheType:
        strategy = engine.niche.get_strategy_by_niche(niche)
        assert strategy is not None
        goal = GrowthGoal(niche=niche.value, name=f"{niche.value} goal")
        plan = engine.niche.generate_execution_plan(goal, strategy)
        assert len(plan.tactics) >= 0
        assert len(plan.milestones) == len(strategy.phases)
