# mindmesh/agents/hardware_bridge.py
"""
MindMesh Secure Edge Gateway Isolation Bridge Agent (Phase 10)
Sanitizes telemetry structures, tracks ingress traffic rate caps, and manages egress packet routing.
"""

import asyncio
import json
import logging
import time
import uuid
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mqtt_client import MindMeshMQTTClient
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

logger = logging.getLogger("mindmesh.agents.hardware_bridge")

class HardwareBridgeAgent(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, mqtt_host="127.0.0.1", mqtt_port=1883, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["bridge.ingress"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.client = MindMeshMQTTClient(host=mqtt_host, port=mqtt_port)
        self.degraded = False
        self.msg_counts = {}  # topic -> (count, base_timestamp)
        self.command_queue = asyncio.Queue(maxsize=50)
        self._bridge_tasks = []
        
        # Mint our explicit ingress scope barrier boundary key token
        self.bridge_token = self.token_authority.create_token(
            session_id="bridge-hardware-isolation-token",
            capabilities=["bridge.ingress"],
            lifespan=86400
        )

    def apply_retry_params(self, params: dict) -> None:
        pass

    @property
    def status(self) -> dict:
        return {
            "connected": self.client.connected,
            "degraded": self.degraded,
            "msg_counts": {k: v[0] for k, v in self.msg_counts.items()},
            "pending_commands": self.command_queue.qsize()
        }

    def _is_rate_limited(self, topic: str) -> bool:
        now = int(time.time())
        if topic not in self.msg_counts:
            self.msg_counts[topic] = (1, now)
            return False
        
        count, start_time = self.msg_counts[topic]
        if now == start_time:
            if count >= 50:
                return True
            self.msg_counts[topic] = (count + 1, start_time)
            return False
        else:
            self.msg_counts[topic] = (1, now)
            return False

    def _validate_and_sanitize_payload(self, payload_str: str) -> dict | None:
        """
        Enforces token sanitization barriers. Blocks payloads containing command injection parameters
        (such as action verbs or execution keys) to neutralize Confused Deputy vulnerabilities.
        """
        try:
            data = json.loads(payload_str)
            if not isinstance(data, dict):
                return None
            
            # Drop frame immediately if structural triggers are detected
            blacklisted_keys = ["action", "set_load", "open_valve", "command", "payload", "type"]
            for key in blacklisted_keys:
                if key in data:
                    logger.warning("Sanitization drop: malicious executive command word block intercepted.")
                    return None
            
            allowed_telemetry = [
                "storage_kwh", "generation_kw", "load_kw", "shedding",
                "flow_rate", "valves", "active_valve", "perimeter_breached", "last_heartbeat"
            ]
            
            sanitized = {}
            for k, v in data.items():
                if k in allowed_telemetry:
                    sanitized[k] = v
                else:
                    return None  # Drop unidentified input parameters completely
            return sanitized
        except ValueError:
            return None

    async def run(self):
        await self.bus.register(self.agent_id, self.capabilities)
        self.queue = await self.bus.get_queue(self.agent_id)

        connected = await self.client.connect(client_id=self.agent_id)
        if not connected:
            logger.warning("Edge broker connection refused. Initializing in isolated DEGRADED state mode.")
            self.degraded = True
            asyncio.create_task(self._reconnect_loop())
        else:
            await self._setup_subscriptions()

        self._bridge_tasks.append(asyncio.create_task(self._ingress_loop()))
        self._bridge_tasks.append(asyncio.create_task(self._egress_loop()))
        self._bridge_tasks.append(asyncio.create_task(self._bus_receiver()))

        try:
            while True:
                await asyncio.sleep(1.0)
        except asyncio.CancelledError:
            for task in self._bridge_tasks:
                task.cancel()
            await self.client.disconnect()

    async def _setup_subscriptions(self):
        await self.client.subscribe("estate/solar/telemetry")
        await self.client.subscribe("estate/hydro/telemetry")

    async def _reconnect_loop(self):
        while self.degraded:
            await asyncio.sleep(10.0)
            if await self.client.connect(client_id=self.agent_id):
                logger.info("Edge isolation gateway reconnected to local loopback infrastructure broker.")
                self.degraded = False
                await self._setup_subscriptions()
                break

    async def _ingress_loop(self):
        try:
            async for topic, payload_str in self.client.message_stream():
                if self._is_rate_limited(topic):
                    logger.warning("Ingress traffic limit exceeded on topic %s. Dropping data frame.", topic)
                    continue

                sanitized = self._validate_and_sanitize_payload(payload_str)
                if sanitized is None:
                    # Write security warnings directly to the activity log streams
                    act_logger = logging.getLogger("mindmesh.activity")
                    act_logger.info(json.dumps({
                        "timestamp": "2026-05-23T18:30:00Z",
                        "agent_id": self.agent_id,
                        "correlation_id": "malicious-injection-intercept",
                        "direction": "IN",
                        "message_type": "security.alert",
                        "status": "blocked_malicious_payload",
                        "token_valid": True,
                        "wiki_hit": False,
                        "circuit_breaker": "closed",
                        "retry_attempted": False
                    }))
                    continue

                receiver = "agent-solar-01" if "solar" in topic else "agent-hydro-01"
                
                bus_msg = {
                    "sender": self.agent_id,
                    "receiver": receiver,
                    "correlation_id": str(uuid.uuid4()),
                    "token": self.bridge_token,
                    "type": "bridge.ingress",
                    "payload": sanitized
                }
                await self.bus.send_message(receiver, bus_msg)
        except asyncio.CancelledError:
            pass

    async def _egress_loop(self):
        try:
            while True:
                topic, payload_str = await self.command_queue.get()
                if self.client.connected:
                    await self.client.publish(topic, payload_str, qos=1)
                self.command_queue.task_done()
        except asyncio.CancelledError:
            pass

    async def _bus_receiver(self):
        try:
            while True:
                msg = await self.queue.get()
                pld = msg.get("payload", {})
                msg_type = msg.get("type", "")
                
                if msg_type in ["asset.solar", "asset.hydrology"] and pld.get("action") in ["set_load", "set_flow", "open_valve"]:
                    sub_topic = msg_type.split(".")[-1]
                    topic = f"estate/commands/{sub_topic}"
                    await self.command_queue.put((topic, json.dumps(pld)))
                self.queue.task_done()
        except asyncio.CancelledError:
            pass
