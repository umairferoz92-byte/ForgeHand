#!/usr/bin/env python3
"""Forgehand Growth Desktop - Python Backend."""

from __future__ import annotations

import json
import sys
import tempfile
import shutil
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot, QUrl
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtWidgets import QApplication

from forgehand_warden.db import Database, DatabaseConfig

from forgehand_growth import (
    GrowthEngine,
    GrowthGoal,
    GrowthStatus,
    NicheStrategyEngine,
    NicheType,
)


class ForgehandBackend(QObject):
    """Qt backend exposing GrowthEngine functionality to QML."""

    nichesLoaded = pyqtSignal(list)
    strategyLoaded = pyqtSignal(dict)
    planGenerated = pyqtSignal(dict)
    healerResult = pyqtSignal(dict)
    errorOccurred = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._engine: GrowthEngine | None = None
        self._init_engine()

    def _init_engine(self) -> None:
        """Initialize the GrowthEngine with a database copy."""
        try:
            # Use user-writable config directory instead of /tmp
            config_dir = Path.home() / ".forgehand"
            config_dir.mkdir(parents=True, exist_ok=True)
            
            db_path = config_dir / "growth.db"
            
            # Copy source DB if target doesn't exist
            source_db = Path.cwd() / "growth.db"
            if not db_path.exists():
                if source_db.exists():
                    shutil.copyfile(source_db, db_path)
                elif Path("/tmp/test.db").exists():
                    shutil.copyfile("/tmp/test.db", db_path)
            
            db = Database(DatabaseConfig(path=str(db_path)))
            self._engine = GrowthEngine(db)
        except Exception as exc:  # noqa: BLE001
            self.errorOccurred.emit(f"Failed to initialize engine: {exc}")

    @pyqtSlot()
    def load_niches(self) -> None:
        """Load all available niche strategies."""
        if not self._engine:
            self.errorOccurred.emit("Engine not initialized")
            return

        try:
            niches = []
            for niche in NicheType:
                strategy = self._engine.niche.get_strategy_by_niche(niche)
                niches.append({
                    "id": niche.value,
                    "name": niche.value.title(),
                    "available": strategy is not None,
                    "phases": len(strategy.phases) if strategy else 0,
                })
            self.nichesLoaded.emit(niches)
        except Exception as exc:  # noqa: BLE001
            self.errorOccurred.emit(f"Failed to load niches: {exc}")

    @pyqtSlot(str)
    def load_strategy(self, niche_id: str) -> None:
        """Load a specific niche strategy."""
        if not self._engine:
            self.errorOccurred.emit("Engine not initialized")
            return

        try:
            niche = NicheType(niche_id)
            strategy = self._engine.niche.get_strategy_by_niche(niche)
            if not strategy:
                self.errorOccurred.emit(f"No strategy for niche '{niche_id}'")
                return

            phases = []
            for phase in strategy.phases:
                tactics = []
                for tactic in phase.tactics:
                    tactics.append({
                        "name": tactic.name,
                        "platform": tactic.platform.value,
                        "budget_usd": tactic.budget_usd,
                    })
                phases.append({
                    "name": phase.name,
                    "duration_weeks": phase.duration_weeks,
                    "description": phase.description,
                    "tactics": tactics,
                })

            self.strategyLoaded.emit({
                "name": strategy.name,
                "niche": strategy.niche_type.value,
                "phases": phases,
            })
        except Exception as exc:  # noqa: BLE001
            self.errorOccurred.emit(f"Failed to load strategy: {exc}")

    @pyqtSlot(str, float, int)
    def generate_plan(self, niche_id: str, budget: float, weeks: int) -> None:
        """Generate an execution plan for a niche."""
        if not self._engine:
            self.errorOccurred.emit("Engine not initialized")
            return

        # Basic input validation
        if budget < 0:
            self.errorOccurred.emit("Budget cannot be negative")
            return
        if weeks <= 0:
            self.errorOccurred.emit("Timeline must be at least 1 week")
            return
        if weeks > 104:  # 2 years limit
            self.errorOccurred.emit("Timeline cannot exceed 104 weeks")
            return

        try:
            niche = NicheType(niche_id)
            strategy = self._engine.niche.get_strategy_by_niche(niche)
            if not strategy:
                self.errorOccurred.emit(f"No strategy for niche '{niche_id}'")
                return

            goal = GrowthGoal(
                niche=niche.value,
                name=f"{niche.value.title()} Growth",
                target_platforms=["linkedin", "twitter"],
                budget_usd=budget,
            )
            plan = self._engine.niche.generate_execution_plan(
                goal, strategy, budget_usd=budget, timeline_weeks=weeks
            )

            milestones = []
            for m in plan.milestones:
                milestones.append({
                    "week": m["week"],
                    "phase": m["phase"],
                    "description": m["description"],
                })

            tactics = []
            for t in plan.tactics:
                tactics.append({
                    "name": t.name,
                    "platform": t.platform.value,
                    "budget_usd": t.budget_usd,
                })

            self.planGenerated.emit({
                "tactics_count": len(plan.tactics),
                "milestones_count": len(plan.milestones),
                "budget": budget,
                "milestones": milestones,
                "tactics": tactics,
            })
        except Exception as exc:  # noqa: BLE001
            self.errorOccurred.emit(f"Failed to generate plan: {exc}")

    @pyqtSlot()
    def run_healer(self) -> None:
        """Run the healer health check."""
        if not self._engine:
            self.errorOccurred.emit("Engine not initialized")
            return

        try:
            results = {}
            ok = True

            for name in ["social", "campaigns", "niche", "analytics", "security", "developer"]:
                try:
                    getattr(self._engine, name)
                    results[name] = {"status": "OK", "error": None}
                except Exception as exc:  # noqa: BLE001
                    results[name] = {"status": "FAILED", "error": str(exc)}
                    ok = False

            missing = []
            for niche in NicheType:
                if self._engine.niche.get_strategy_by_niche(niche) is None:
                    missing.append(niche.value)

            if missing:
                results["niches"] = {"status": "MISSING", "error": f"Missing strategies: {missing}"}
                ok = False
            else:
                results["niches"] = {"status": "OK", "error": None}

            self.healerResult.emit({
                "healthy": ok,
                "results": results,
            })
        except Exception as exc:  # noqa: BLE001
            self.errorOccurred.emit(f"Healer failed: {exc}")


def main() -> int:
    """Main entry point for the desktop app."""
    app = QApplication(sys.argv)
    app.setApplicationName("Forgehand Growth")
    app.setOrganizationName("Forgehand")

    engine = QQmlApplicationEngine()
    engine.setOutputWarningsToStandardError(True)
    backend = ForgehandBackend()
    engine.rootContext().setContextProperty("backend", backend)

    # Use local QML files for development (QRC has issues with PyQt6 resource loading)
    local_qml = Path(__file__).parent / "qml" / "Main.qml"
    print(f"Loading local QML: {local_qml}")
    engine.load(QUrl.fromLocalFile(str(local_qml.absolute())))
    
    if not engine.rootObjects():
        print("CRITICAL: Failed to load QML root object.")
        return -1

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())