#!/usr/bin/env python3
"""
Verification script for NicheStrategyEngine - tests all 16 niches, loading against growth.db,
and confirming plan generation works for each niche.
"""

import sys
import time
import uuid
import json

sys.path.append("/home/coder/forgehand/forgehand-growth/src")
sys.path.append("/home/coder/forgehand/forgehand-warden/src")

from forgehand_growth.niche_strategies import NicheStrategyEngine, NicheType, NicheStrategy, StrategyPlan
from forgehand_growth.growth_engine import GrowthGoal
from forgehand_warden.db import get_database

def verify_niche_strategies():
    print("=" * 60)
    print("NICHE STRATEGY ENGINE VERIFICATION (NICHE-01)")
    print("=" * 60)
    
    db = get_database("/home/coder/forgehand/forgehand-growth/growth.db")
    engine = NicheStrategyEngine(db)
    
    results = {
        "total_niches": len(NicheType),
        "loaded_niches": [],
        "plan_generations": [],
        "errors": []
    }
    
    print(f"\nExpected Niches: {len(NicheType)}")
    for niche_type in NicheType:
        print(f"\n--- Verifying Niche: {niche_type.value} ---")
        try:
            # 1. Load strategy from engine / DB
            strategy = engine.get_or_create_strategy(niche_type)
            if not strategy:
                raise ValueError(f"Strategy for {niche_type.value} could not be loaded or created")
            
            print(f"  ✓ Loaded strategy: {strategy.name} (ID: {strategy.id[:8]}...)")
            print(f"    Phases: {len(strategy.phases)}, Benchmarks: {len(strategy.benchmarks)}, Stack items: {len(strategy.recommended_stack)}")
            
            results["loaded_niches"].append({
                "niche": niche_type.value,
                "strategy_name": strategy.name,
                "phases_count": len(strategy.phases),
                "benchmarks_count": len(strategy.benchmarks)
            })
            
            # 2. Confirm plan generation works
            goal = GrowthGoal(
                id=str(uuid.uuid4()),
                name=f"Test {niche_type.value.title()} Goal",
                description=f"Growth goal for {niche_type.value}",
                niche=niche_type.value,
                target_platforms=["twitter", "linkedin", "youtube"],
                budget_usd=5000.0
            )
            
            plan = engine.generate_execution_plan(goal, strategy, budget_usd=5000.0, timeline_weeks=12)
            if plan and plan.goal_id == goal.id and plan.strategy_id == strategy.id:
                print(f"  ✓ Generated execution plan successfully:")
                print(f"    Tactics included: {len(plan.tactics)}")
                print(f"    Milestones: {len(plan.milestones)}")
                print(f"    Budget allocation entries: {len(plan.budget_allocation)}")
                
                results["plan_generations"].append({
                    "niche": niche_type.value,
                    "tactics_count": len(plan.tactics),
                    "milestones_count": len(plan.milestones),
                    "budget_allocated": sum(plan.budget_allocation.values())
                })
            else:
                raise ValueError(f"Plan generation failed or mismatched IDs for {niche_type.value}")
                
        except Exception as e:
            error_msg = f"Niche {niche_type.value}: {e}"
            results["errors"].append(error_msg)
            print(f"  ✗ Failed {niche_type.value}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    print(f"Total Niches Checked: {len(NicheType)}")
    print(f"Successfully Loaded: {len(results['loaded_niches'])}/{len(NicheType)}")
    print(f"Plans Generated: {len(results['plan_generations'])}/{len(NicheType)}")
    print(f"Errors Encountered: {len(results['errors'])}")
    
    passed = len(results['loaded_niches']) == len(NicheType) and len(results['plan_generations']) == len(NicheType) and not results['errors']
    print(f"\n{'ALL NICHE STRATEGY TESTS PASSED ✓' if passed else 'SOME TESTS FAILED ✗'}")
    
    return results, passed

if __name__ == "__main__":
    results, passed = verify_niche_strategies()
    sys.exit(0 if passed else 1)
