# mindmesh/agents/supervisor.py
"""
MindMesh Sovereign Supervisor Orchestrator Agent (Phase 9)
Integrates a non-blocking local LLM bridge to dynamically compile multi-agent plans
from natural language instructions with an integrated three-tier safety fallback gate.
"""

import asyncio
import uuid
import json
import logging
import time
import os
import urllib.request
import urllib.parse
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority
from mindmesh.core.encryption import DataVault

logger = logging.getLogger("mindmesh.agents.supervisor")

class SupervisorAgent(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, data_vault: DataVault, ollama_worker = None, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["orchestrator.supervisor"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.data_vault = data_vault
        self.ollama_worker = ollama_worker

    def apply_retry_params(self, params: dict) -> None:
        """Supervisor operates on a direct commit timeline and skips automatic retry hooks."""
        pass

    async def _query_local_llm(self, system_prompt: str, user_prompt: str) -> dict | None:
        """
        Dispatches a structured JSON inference query to the centralized OllamaWorker.
        """
        try:
            res = await self.ollama_worker.enqueue(system_prompt, user_prompt, timeout=30.0)
            if isinstance(res, dict):
                return res
            return json.loads(str(res))
        except Exception as e:
            logger.warning("SupervisorAgent: Centralized Ollama worker connection bypassed: %s", str(e))
            return None

    async def _build_plan_dynamic(self, goal: str, bus: MessageBus) -> tuple[list[dict] | None, list[str] | None]:
        """
        Queries the live MessageBus capabilities schema to assemble a prompt manifest,
        then evaluates the generated output across structural JSON and registry bounds.
        """
        # Ingest active cluster capabilities live from the bus registry
        active_registry = {}
        for a_id, caps in bus._capabilities.items():
            active_registry[a_id] = caps

        system_prompt = (
            "You are the central coordinator brain of MindMesh OS.\n"
            "Your task is to decompose the user's natural language goal into a sequential plan array.\n\n"
            f"Available active nodes and their exact registered capabilities are: {json.dumps(active_registry)}\n\n"
            "You MUST respond using ONLY a valid JSON object matching this exact schema structural blueprint:\n"
            "{\n"
            '  "plan": [\n'
            '    {"agent_id": "target-agent-id", "type": "required.capability", "payload": {"action": "action_name", ...}}\n'
            '  ],\n'
            '  "required_capabilities": ["required.capability", ...]\n'
            "}\n\n"
            "Rules:\n"
            "1. Never reference an agent_id or capability type not listed in the active registry above.\n"
            "2. All steps must execute sequentially to fulfill the intent.\n"
            "3. Output raw valid JSON only. Do not wrap in markdown or add conversational filler."
        )

        llm_output = await self._query_local_llm(system_prompt, goal)
        if not llm_output:
            return None, None

        # --- GATE 1: STRUCTURAL JSON VALIDATION ---
        if "plan" not in llm_output or not isinstance(llm_output["plan"], list):
            logger.warning("Supervisor Gate 1 Failure: Malformed schema format block returned from LLM.")
            return None, None

        # --- GATE 2: CAPABILITY REGISTRY CROSS-CHECK ---
        validated_plan = []
        for step in llm_output["plan"]:
            if not all(k in step for k in ("agent_id", "type", "payload")):
                logger.warning("Supervisor Gate 1 Failure: Step dictionary missing parameters.")
                return None, None
            
            a_id = step["agent_id"]
            cap_type = step["type"]
            
            if a_id not in active_registry or cap_type not in active_registry[a_id]:
                logger.warning("Supervisor Gate 2 Failure: Model hallucinated phantom agent or capability: %s -> %s", a_id, cap_type)
                return None, None
                
            validated_plan.append(step)

        required_caps = llm_output.get("required_capabilities", list(set(s["type"] for s in validated_plan)))
        return validated_plan, required_caps

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        goal = payload.get("goal", "")

        fallback_used = False
        plan, required_capabilities = await self._build_plan_dynamic(goal, self.bus)

        # --- GATE 3: DETERMINISTIC SAFE FALLBACK PLANE ---
        if plan is None:
            logger.warning("Supervisor Gate 3 Active: Dynamic planning failed or aborted. Deploying safe conservation fallback.")
            fallback_used = True
            plan = [
                {"agent_id": "agent-solar-01", "type": "asset.solar", "payload": {"action": "set_load", "load_kw": 2.0}},
                {"agent_id": "agent-hydro-01", "type": "asset.hydrology", "payload": {"action": "set_flow", "flow_rate": 0.5}},
                {"agent_id": "agent-perimeter-01", "type": "asset.perimeter", "payload": {"action": "status"}}
            ]
            required_capabilities = ["asset.solar", "asset.hydrology", "asset.perimeter"]

        # Request just-in-time token boundaries matching execution path allocations
        scoped_token = self.token_authority.create_token(
            session_id=f"plan-dynamic-{int(time.time())}",
            capabilities=required_capabilities,
            lifespan=120
        )

        collected_results = []
        plan_failed = False
        failed_step_info = None

        for step in plan:
            if plan_failed:
                break

            temp_id = f"temp-{uuid.uuid4()}"
            await self.bus.register(temp_id, [])
            temp_queue = await self.bus.get_queue(temp_id)

            request_msg = {
                "sender": temp_id,
                "receiver": step["agent_id"],
                "correlation_id": str(uuid.uuid4()),
                "token": scoped_token,
                "type": step["type"],
                "payload": step["payload"]
            }

            await self.bus.send_message(step["agent_id"], request_msg)

            try:
                response = await asyncio.wait_for(temp_queue.get(), timeout=10.0)
                resp_payload = response.get("payload", {})
                collected_results.append(resp_payload)

                if resp_payload.get("status") != "success":
                    plan_failed = True
                    failed_step_info = f"Step {step['type']} on {step['agent_id']} failed: {resp_payload.get('error', 'Unknown Error')}"
            except asyncio.TimeoutError:
                plan_failed = True
                failed_step_info = f"Step {step['type']} on {step['agent_id']} encountered a transaction timeout."
            finally:
                await self.bus.unregister(temp_id)

        # Symmetrically seal transaction history report into the local DataVault
        summary = {
            "goal": goal,
            "steps_completed": len(collected_results),
            "fallback_used": fallback_used,
            "status": "aborted" if plan_failed else "completed",
            "results": collected_results,
            "timestamp": time.time()
        }

        encrypted_report = self.data_vault.encrypt(json.dumps(summary))
        await self.send_response(message, {
            "status": "error" if plan_failed else "success",
            "encrypted_report": encrypted_report,
            "fallback_deployed": fallback_used
        })
