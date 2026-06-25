"""
SlackAlerter — Team tier and above.
Sends formatted Slack messages when AlertManager fires a SIGNAL frame.

Usage:
    from chorusmesh.alerts import SlackAlerter
    from prism.cluster.alerts import AlertManager

    slack = SlackAlerter(webhook_url=os.getenv("SLACK_WEBHOOK_URL"),
                         channel="#ops-alerts")
    alerts = AlertManager(fabric=fabric, extra_channels=[slack])
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from chorusmesh.license import require

logger = logging.getLogger(__name__)

_LEVEL_EMOJI = {"info": ":information_source:", "warning": ":warning:", "critical": ":rotating_light:"}
_LEVEL_COLOR = {"info": "#36a64f", "warning": "#ff9f00", "critical": "#e01e5a"}


class SlackAlerter:
    def __init__(self, webhook_url: str, channel: str = "#alerts",
                 username: str = "ChorusMesh") -> None:
        require("slack")   # blocks if not Team+
        self.webhook_url = webhook_url
        self.channel     = channel
        self.username    = username

    async def send(self, level: str, event_type: str, title: str,
                   message: str, data: dict[str, Any], node_id: str) -> None:
        emoji = _LEVEL_EMOJI.get(level, ":bell:")
        color = _LEVEL_COLOR.get(level, "#cccccc")
        fields = [{"title": k, "value": str(v), "short": True}
                  for k, v in list(data.items())[:6]]
        payload = {
            "channel":  self.channel,
            "username": self.username,
            "attachments": [{
                "color":    color,
                "fallback": f"{emoji} [{level.upper()}] {title}",
                "title":    f"{emoji} {title}",
                "text":     message,
                "fields":   [{"title": "Node", "value": node_id, "short": True},
                              {"title": "Event", "value": event_type, "short": True}]
                             + fields,
                "footer":   "ChorusMesh AlertManager",
                "ts":       __import__("time").time(),
            }],
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.post(self.webhook_url, json=payload)
                r.raise_for_status()
                logger.info("Slack alert sent: %s", title)
        except Exception as exc:
            logger.error("Slack alert failed: %s", exc)
