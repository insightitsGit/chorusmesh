"""
PagerDutyAlerter — Team tier and above.
Uses PagerDuty Events API v2 to create/resolve incidents.

Usage:
    from chorusmesh.alerts import PagerDutyAlerter

    pd = PagerDutyAlerter(integration_key=os.getenv("PAGERDUTY_INTEGRATION_KEY"))
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from chorusmesh.license import require

logger = logging.getLogger(__name__)

_PD_URL = "https://events.pagerduty.com/v2/enqueue"
_SEVERITY_MAP = {"info": "info", "warning": "warning", "critical": "critical"}


class PagerDutyAlerter:
    def __init__(self, integration_key: str) -> None:
        require("pagerduty")
        self.integration_key = integration_key

    async def send(self, level: str, event_type: str, title: str,
                   message: str, data: dict[str, Any], node_id: str) -> None:
        severity = _SEVERITY_MAP.get(level, "warning")
        # Only page on warning or critical — skip info
        if level == "info":
            return

        payload = {
            "routing_key":  self.integration_key,
            "event_action": "trigger",
            "dedup_key":    f"chorusmesh-{node_id}-{event_type}",
            "payload": {
                "summary":       title,
                "severity":      severity,
                "source":        node_id,
                "timestamp":     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "custom_details": {**data, "message": message, "node_id": node_id},
            },
            "client":     "ChorusMesh AlertManager",
            "client_url": "https://github.com/insightitsGit/chorusmesh",
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.post(_PD_URL, json=payload)
                r.raise_for_status()
                logger.info("PagerDuty alert triggered: %s", title)
        except Exception as exc:
            logger.error("PagerDuty alert failed: %s", exc)

    async def resolve(self, node_id: str, event_type: str) -> None:
        """Resolve an open incident when the condition clears."""
        payload = {
            "routing_key":  self.integration_key,
            "event_action": "resolve",
            "dedup_key":    f"chorusmesh-{node_id}-{event_type}",
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.post(_PD_URL, json=payload)
                r.raise_for_status()
        except Exception as exc:
            logger.error("PagerDuty resolve failed: %s", exc)
