#!/usr/bin/env python3
"""Forgehand Growth CLI.

Usage:
    forgehand-growth niches
    forgehand-growth strategy <niche>
    forgehand-growth plan <niche> [--budget USD] [--weeks N]
    forgehand-growth healer
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

from forgehand_warden.db import Database, DatabaseConfig

from forgehand_growth import (
    GrowthEngine,
    GrowthGoal,
    GrowthStatus,
    NicheStrategyEngine,
    NicheType,
)


def _build_engine() -> GrowthEngine:
    # Use user-writable config directory instead of /tmp
    config_dir = Path.home() / ".forgehand"
    config_dir.mkdir(parents=True, exist_ok=True)
    
    db_path = config_dir / "growth.db"
    
    # Copy source DB if target doesn't exist
    source_db = Path.cwd() / "growth.db"
    if not db_path.exists():
        if source_db.exists():
            shutil.copyfile(source_db, db_path)
        elif Path(tempfile.gettempdir()) / "test.db":
            shutil.copyfile(str(Path(tempfile.gettempdir()) / "test.db"), db_path)
    
    db = Database(DatabaseConfig(path=str(db_path)))
    return GrowthEngine(db)


def cmd_niches(args: argparse.Namespace) -> int:
    engine = _build_engine()
    print("Available niche strategies:")
    for niche in NicheType:
        strategy = engine.niche.get_strategy_by_niche(niche)
        status = "OK" if strategy else "MISSING"
        phases = len(strategy.phases) if strategy else 0
        print(f"  {niche.value:18s} [{status}] {phases} phases")
    return 0


def cmd_strategy(args: argparse.Namespace) -> int:
    engine = _build_engine()
    niche = NicheType(args.niche)
    strategy = engine.niche.get_strategy_by_niche(niche)
    if not strategy:
        print(f"No strategy for niche '{args.niche}'", file=sys.stderr)
        return 1
    print(f"Strategy: {strategy.name}")
    print(f"  Niche:  {strategy.niche_type.value}")
    print(f"  Phases: {len(strategy.phases)}")
    for phase in strategy.phases:
        print(f"    - {phase.name} ({phase.duration_weeks}wk): {phase.description}")
        for tactic in phase.tactics:
            print(f"        * {tactic.name} [{tactic.platform.value}] ${tactic.budget_usd}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    engine = _build_engine()
    niche = NicheType(args.niche)
    strategy = engine.niche.get_strategy_by_niche(niche)
    if not strategy:
        print(f"No strategy for niche '{args.niche}'", file=sys.stderr)
        return 1

    goal = GrowthGoal(
        niche=niche.value,
        name=f"{niche.value.title()} Growth",
        target_platforms=["linkedin", "twitter"],
        budget_usd=args.budget or 0.0,
    )
    plan = engine.niche.generate_execution_plan(goal, strategy, budget_usd=args.budget, timeline_weeks=args.weeks)
    print(f"Plan for '{goal.name}' ({niche.value}):")
    print(f"  Tactics:   {len(plan.tactics)}")
    print(f"  Milestones: {len(plan.milestones)}")
    print(f"  Budget:    ${args.budget or 0:.2f}")
    for m in plan.milestones:
        print(f"  Week {m['week']}: {m['phase']} - {m['description']}")
    return 0


def cmd_healer(args: argparse.Namespace) -> int:
    engine = _build_engine()
    ok = True

    for name in ["social", "campaigns", "niche", "analytics", "security", "developer"]:
        try:
            getattr(engine, name)
            print(f"  {name:12s}: OK")
        except Exception as exc:  # noqa: BLE001
            print(f"  {name:12s}: FAILED -> {exc}", file=sys.stderr)
            ok = False

    missing: List[str] = []
    for niche in NicheType:
        if engine.niche.get_strategy_by_niche(niche) is None:
            missing.append(niche.value)
    if missing:
        print(f"  niches:    MISSING strategies for {missing}", file=sys.stderr)
        ok = False
    else:
        print(f"  niches:    OK ({len(NicheType)} strategies)")

    print("healer:", "HEALTHY" if ok else "UNHEALTHY", file=sys.stderr if not ok else sys.stdout)
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forgehand-growth",
        description="Forgehand Growth Engine CLI - Build → Test → Grow",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_niches = sub.add_parser("niches", help="List available niche strategies")
    p_niches.set_defaults(func=cmd_niches)

    p_strategy = sub.add_parser("strategy", help="Show a niche strategy")
    p_strategy.add_argument("niche", choices=[n.value for n in NicheType])
    p_strategy.set_defaults(func=cmd_strategy)

    p_plan = sub.add_parser("plan", help="Generate an execution plan")
    p_plan.add_argument("niche", choices=[n.value for n in NicheType])
    p_plan.add_argument("--budget", type=float, default=None, help="Total budget USD")
    p_plan.add_argument("--weeks", type=int, default=None, help="Timeline weeks")
    p_plan.set_defaults(func=cmd_plan)

    p_healer = sub.add_parser("healer", help="Verify the engine is healthy")
    p_healer.set_defaults(func=cmd_healer)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
