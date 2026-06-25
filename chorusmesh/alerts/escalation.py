"""
EscalationChain — Business tier and above.
Fires warning → if unacknowledged after N minutes → critical page.

Usage:
    from chorusmesh.alerts import EscalationChain, EscalationRule

    chain = EscalationChain(rules=[
        EscalationRule(level="warning", channel=slack, wait_minutes=10),
        EscalationRule(level="critical", channel=pagerduty, wait_minutes=0),
    ])
    await chain.fire(event_type="cpu_high", title=..., message=..., data=..., node_id=...)
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

from chorusmesh.license import require

logger = logging.getLogger(__name__)


class AlertChannel(Protocol):
    async def send(self, level: str, event_type: str, title: str,
                   message: str, data: dict[str, Any], node_id: str) -> None: ...


@dataclass
class EscalationRule:
    level:        str           # "warning" | "critical"
    channel:      AlertChannel
    wait_minutes: int = 0       # wait this long before firing the NEXT rule


@dataclass
class EscalationChain:
    rules: list[EscalationRule] = field(default_factory=list)
    # Track active escalations: event_key → asyncio.Task
    _tasks: dict[str, asyncio.Task] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        require("escalation_chains")

    async def fire(self, event_type: str, title: str, message: str,
                   data: dict[str, Any], node_id: str) -> None:
        key = f"{node_id}:{event_type}"
        if key in self._tasks and not self._tasks[key].done():
            logger.debug("Escalation already running for %s", key)
            return

        async def _run() -> None:
            for i, rule in enumerate(self.rules):
                if i > 0 and rule.wait_minutes > 0:
                    logger.info("Escalation: waiting %dm before %s stage for %s",
                                rule.wait_minutes, rule.level, key)
                    await asyncio.sleep(rule.wait_minutes * 60)

                # Check if acknowledged (key removed from _tasks) before firing
                if key not in self._tasks:
                    logger.info("Escalation acknowledged — stopping for %s", key)
                    return

                await rule.channel.send(rule.level, event_type, title, message, data, node_id)

        task = asyncio.create_task(_run())
        self._tasks[key] = task
        task.add_done_callback(lambda t: self._tasks.pop(key, None))

    def acknowledge(self, node_id: str, event_type: str) -> None:
        """Call when the condition clears to stop further escalation."""
        key = f"{node_id}:{event_type}"
        task = self._tasks.pop(key, None)
        if task:
            task.cancel()
            logger.info("Escalation acknowledged for %s", key)
