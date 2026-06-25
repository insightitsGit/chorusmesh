"""
KafkaTransport — Team tier and above.
Drop-in replacement for the default HTTP CHORUS broadcast.
CHORUS frames are published to a Kafka topic; all nodes consume from it.
This replaces point-to-point HTTP with a durable, replayable bus.

Usage:
    from chorusmesh.transport import KafkaTransport

    transport = KafkaTransport(
        bootstrap_servers="kafka:9092",
        topic="chorusmesh-frames",
        group_id="node-green",
    )
    await transport.connect()
    await transport.publish(frame_type="HEALTH", payload={...})
    # Subscribe in background:
    await transport.subscribe(on_frame=my_handler)
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Awaitable, Callable

from chorusmesh.license import require

logger = logging.getLogger(__name__)

OnFrameCallback = Callable[[str, dict[str, Any]], Awaitable[None]]


class KafkaTransport:
    def __init__(self, bootstrap_servers: str, topic: str = "chorusmesh-frames",
                 group_id: str = "chorusmesh") -> None:
        require("kafka")
        self.bootstrap_servers = bootstrap_servers
        self.topic    = topic
        self.group_id = group_id
        self._producer: Any = None
        self._consumer: Any = None

    async def connect(self) -> None:
        try:
            from aiokafka import AIOKafkaProducer, AIOKafkaConsumer  # type: ignore
        except ImportError:
            raise ImportError("pip install chorusmesh[kafka]")

        self._producer = AIOKafkaProducer(bootstrap_servers=self.bootstrap_servers)
        await self._producer.start()
        logger.info("KafkaTransport producer connected to %s", self.bootstrap_servers)

    async def publish(self, frame_type: str, payload: dict[str, Any],
                      source_node: str = "", seq: int = 0) -> None:
        if not self._producer:
            raise RuntimeError("Call connect() first")
        frame = {
            "frame_type":  frame_type,
            "source_node": source_node,
            "seq":         seq,
            "ts":          time.time(),
            "payload":     payload,
        }
        await self._producer.send_and_wait(
            self.topic,
            value=json.dumps(frame).encode(),
        )

    async def subscribe(self, on_frame: OnFrameCallback,
                        node_id: str = "") -> None:
        try:
            from aiokafka import AIOKafkaConsumer  # type: ignore
        except ImportError:
            raise ImportError("pip install chorusmesh[kafka]")

        consumer = AIOKafkaConsumer(
            self.topic,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.group_id,
            auto_offset_reset="latest",
        )
        await consumer.start()
        logger.info("KafkaTransport consumer subscribed to %s", self.topic)
        try:
            async for msg in consumer:
                try:
                    frame = json.loads(msg.value)
                    # Skip our own frames
                    if frame.get("source_node") == node_id:
                        continue
                    await on_frame(frame["frame_type"], frame)
                except Exception as exc:
                    logger.error("KafkaTransport frame error: %s", exc)
        finally:
            await consumer.stop()

    async def disconnect(self) -> None:
        if self._producer:
            await self._producer.stop()
