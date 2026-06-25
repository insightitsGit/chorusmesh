"""
NATSTransport — Team tier and above.
Uses NATS JetStream as the CHORUS frame bus. Lower latency than Kafka,
simpler ops — good choice for clusters under 20 nodes.

Usage:
    from chorusmesh.transport import NATSTransport

    transport = NATSTransport(servers="nats://localhost:4222",
                              subject="chorusmesh.frames")
    await transport.connect()
    await transport.publish("HEALTH", payload={...})
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Awaitable, Callable

from chorusmesh.license import require

logger = logging.getLogger(__name__)
OnFrameCallback = Callable[[str, dict[str, Any]], Awaitable[None]]


class NATSTransport:
    def __init__(self, servers: str = "nats://localhost:4222",
                 subject: str = "chorusmesh.frames") -> None:
        require("nats")
        self.servers = servers
        self.subject = subject
        self._nc: Any = None

    async def connect(self) -> None:
        try:
            import nats  # type: ignore
        except ImportError:
            raise ImportError("pip install chorusmesh[nats]")
        self._nc = await nats.connect(self.servers)
        logger.info("NATSTransport connected to %s", self.servers)

    async def publish(self, frame_type: str, payload: dict[str, Any],
                      source_node: str = "", seq: int = 0) -> None:
        if not self._nc:
            raise RuntimeError("Call connect() first")
        frame = {
            "frame_type":  frame_type,
            "source_node": source_node,
            "seq":         seq,
            "ts":          time.time(),
            "payload":     payload,
        }
        await self._nc.publish(self.subject, json.dumps(frame).encode())

    async def subscribe(self, on_frame: OnFrameCallback,
                        node_id: str = "") -> None:
        if not self._nc:
            raise RuntimeError("Call connect() first")

        async def _handler(msg: Any) -> None:
            try:
                frame = json.loads(msg.data)
                if frame.get("source_node") == node_id:
                    return
                await on_frame(frame["frame_type"], frame)
            except Exception as exc:
                logger.error("NATSTransport frame error: %s", exc)

        await self._nc.subscribe(self.subject, cb=_handler)
        logger.info("NATSTransport subscribed to %s", self.subject)

    async def disconnect(self) -> None:
        if self._nc:
            await self._nc.close()
