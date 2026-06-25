"""
CustomRuleSet — Team tier and above.
Write alert rules in plain Python expressions evaluated against health snapshots.

Usage:
    from chorusmesh.alerts import CustomRuleSet, CustomRule

    rules = CustomRuleSet([
        CustomRule("gpu_temp_high",   "gpu_temp_c > 85",   level="warning"),
        CustomRule("queue_overload",  "queue_depth > 1000", level="critical"),
        CustomRule("low_hit_rate",    "cache_hit_pct < 40", level="warning"),
    ])
    fired = rules.evaluate(health_snapshot)
    for event_type, level, message in fired:
        await alert_manager.send_alert(level, event_type, message, ...)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from chorusmesh.license import require

logger = logging.getLogger(__name__)


@dataclass
class CustomRule:
    name:       str    # event_type string used in SIGNAL frames
    expression: str    # Python expression evaluated with health dict as locals
    level:      str = "warning"   # "info" | "warning" | "critical"
    message:    str = ""          # if empty, auto-generated from expression

    def evaluate(self, health: dict[str, Any]) -> bool:
        try:
            return bool(eval(self.expression, {"__builtins__": {}}, health))  # noqa: S307
        except Exception as exc:
            logger.debug("CustomRule '%s' eval error: %s", self.name, exc)
            return False

    @property
    def alert_message(self) -> str:
        return self.message or f"Custom rule triggered: {self.expression}"


class CustomRuleSet:
    def __init__(self, rules: list[CustomRule]) -> None:
        require("custom_rules")
        self.rules = rules

    def evaluate(self, health: dict[str, Any]) -> list[tuple[str, str, str]]:
        """Returns list of (event_type, level, message) for every rule that fired."""
        fired = []
        for rule in self.rules:
            if rule.evaluate(health):
                fired.append((rule.name, rule.level, rule.alert_message))
                logger.info("CustomRule fired: %s [%s]", rule.name, rule.level)
        return fired

    def add(self, rule: CustomRule) -> None:
        self.rules.append(rule)

    def remove(self, name: str) -> None:
        self.rules = [r for r in self.rules if r.name != name]
