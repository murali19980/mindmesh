# mindmesh/agents/solar_manager.py
"""
MindMesh Solar Energy Lifecycle Management Agent Node (Phase 10)
Handles battery storage thresholds and telemetry data ingestion streams from the edge bridge.
"""

import asyncio
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

class SolarManagerAgent(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["asset.solar"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.storage_kwh = 100.0
        self.generation_kw = 0.0
        self.load_kw = 5.0
        self.shedding = False

    def apply_retry_params(self, params: dict) -> None:
        pass

    async def process(self, message: dict) -> None:
        msg_type = message.get("type", "")
        payload = message.get("payload", {})

        # --- EXTENSION: INGEST RAW SANITIZED DATA SEGMENTS FROM SECURE BRIDGE ---
        if msg_type == "bridge.ingress":
            self.storage_kwh = payload.get("storage_kwh", self.storage_kwh)
            self.generation_kw = payload.get("generation_kw", self.generation_kw)
            self.load_kw = payload.get("load_kw", self.load_kw)
            self.shedding = payload.get("shedding", self.shedding)
            
            await self.send_response(message, {"status": "success", "info": "Ingress parameters synced."})
            return

        action = payload.get("action")
        if action == "set_load":
            self.load_kw = payload.get("load_kw", self.load_kw)
            if self.load_kw > 15.0:
                self.shedding = True
                await self.send_response(message, {"status": "success", "load_kw": self.load_kw, "info": "CRITICAL_LOAD_SHEDDING_TRIGGERED"})
            else:
                await self.send_response(message, {"status": "success", "load_kw": self.load_kw, "info": "LOAD_LEVEL_SET_STABLE"})
        elif action == "update_sunlight":
            irradiance = payload.get("irradiance_kw", 0.0)
            self.generation_kw = irradiance * 1.2
            self.storage_kwh = min(150.0, self.storage_kwh + (self.generation_kw * 0.1))
            await self.send_response(message, {"status": "success", "storage_kwh": self.storage_kwh})
        elif action == "status":
            await self.send_response(message, {
                "status": "success",
                "storage_kwh": self.storage_kwh,
                "generation_kw": self.generation_kw,
                "load_kw": self.load_kw,
                "shedding": self.shedding
            })
        else:
            await self.send_response(message, {"status": "error", "error": "Unknown operational instruction block."})
