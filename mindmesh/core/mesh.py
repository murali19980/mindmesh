# mindmesh/core/mesh.py
"""
MindMesh Shared Async Message Bus (Phase 7)
Coordinates non-blocking message routing channels across asynchronous task nodes.
Enhanced with thread-safe unregister capabilities to allow temporary execution endpoints.
"""

import asyncio
import logging

logger = logging.getLogger("mindmesh.core.mesh")

class MessageBus:
    def __init__(self):
        self._queues = {}
        self._capabilities = {}
        self._lock = asyncio.Lock()

    async def register(self, agent_id: str, capabilities: list[str]) -> None:
        """Mounts active communication channels and allocates a standard FIFO queue."""
        async with self._lock:
            self._queues[agent_id] = asyncio.Queue()
            self._capabilities[agent_id] = list(capabilities)
            logger.info("Agent registered successfully: %s with capabilities: %s", agent_id, capabilities)

    async def unregister(self, agent_id: str) -> None:
        """Phase 7 Addition: Dynamically tears down ephemeral queues to free memory blocks."""
        async with self._lock:
            if agent_id in self._queues:
                del self._queues[agent_id]
            if agent_id in self._capabilities:
                del self._capabilities[agent_id]

    async def discover(self, capability: str) -> list[str]:
        """
        Perform a semantic capabilities lookup of active functional capabilities.
        Returns a list of matching agent IDs that advertise the requested capability.
        """
        async with self._lock:
            matching_agents = [
                agent_id for agent_id, caps in self._capabilities.items()
                if capability in caps
            ]
            logger.debug("Discovered agents for capability '%s': %s", capability, matching_agents)
            return matching_agents

    async def get_queue(self, agent_id: str) -> asyncio.Queue:
        async with self._lock:
            if agent_id not in self._queues:
                raise KeyError(f"Agent ID '{agent_id}' is not registered on the bus.")
            return self._queues[agent_id]

    async def send_message(self, receiver_id: str, message: dict) -> None:
        """Routes payload blocks directly to target receivers if active on the bus."""
        required_keys = {"sender", "receiver", "correlation_id", "token", "type", "payload"}
        missing_keys = required_keys - set(message.keys())
        if missing_keys:
            raise ValueError(f"Malformed message. Missing keys: {missing_keys}")

        async with self._lock:
            if receiver_id not in self._queues:
                raise KeyError(f"Receiver '{receiver_id}' is not registered on the message bus.")
            queue = self._queues[receiver_id]
            
        await queue.put(message)
        logger.debug("Enqueued message from '%s' to '%s' with Correlation ID '%s'", 
                     message['sender'], receiver_id, message['correlation_id'])
