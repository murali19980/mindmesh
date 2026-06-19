# mindmesh/agents/perimeter_security.py
"""
MindMesh Spatial Perimeter Security Node (Phase 6)
Monitors access control point alerts and tracks diagnostic heartbeat metrics.
"""

import logging
import time
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

logger = logging.getLogger("mindmesh.agents.perimeter")

class PerimeterAgent(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["asset.perimeter"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.perimeter_breached = False
        self.last_heartbeat = None

    def apply_retry_params(self, params: dict) -> None:
        super().apply_retry_params(params)
        if "reset_breach" in params:
            self.perimeter_breached = False
            logger.info("Agent %s: Countermeasures confirmed. Sensor state cleared.", self.agent_id)

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        
        if payload.get("test_fault"):
            raise RuntimeError("Simulated perimeter sensor fault")

        action = payload.get("action", "")

        if action == "heartbeat":
            self.last_heartbeat = float(time.time())
            await self.send_response(message, {
                "status": "success",
                "heartbeat_ack": True,
                "last_heartbeat": float(round(self.last_heartbeat, 2))
            })

        elif action == "report_breach":
            self.perimeter_breached = True
            await self.send_response(message, {
                "status": "success",
                "perimeter_breached": self.perimeter_breached,
                "alarm_state": "CRITICAL_ALERT_EMITTED"
            })

        elif action == "status":
            await self.send_response(message, {
                "status": "success",
                "perimeter_breached": self.perimeter_breached,
                "last_heartbeat": float(round(self.last_heartbeat, 2)) if self.last_heartbeat else None
            })
        else:
            await self.send_response(message, {"status": "error", "error": f"Unsupported sequence action: '{action}'"})
