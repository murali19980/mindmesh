# mindmesh/core/ollama_worker.py
"""
MindMesh Centralized Ollama Request Queue Worker (Phase 13)
Serializes all LLM traffic via an asyncio.Queue, avoiding VRAM contention and system-wide deadlocks.
"""

import asyncio
import json
import urllib.request
import logging

logger = logging.getLogger("mindmesh.core.ollama_worker")

class OllamaWorker:
    def __init__(self, model_name: str = "llama3", base_url: str = "http://127.0.0.1:11434/api/chat"):
        self._queue = asyncio.Queue()
        self._model_name = model_name
        self._base_url = base_url

    async def enqueue(self, system_prompt: str, user_prompt: str, timeout: float = 30.0) -> dict | str:
        """
        Registers an inference request in the serialized queue, creates a future,
        and awaits execution outcome up to the timeout threshold.
        """
        future = asyncio.get_event_loop().create_future()
        await self._queue.put((system_prompt, user_prompt, future))
        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            logger.error("OllamaWorker queue item timed out.")
            raise TimeoutError("Centralized OllamaWorker request execution timed out.")
        except Exception as e:
            logger.error("OllamaWorker queue execution error: %s", e)
            raise e

    async def run(self):
        """
        Serial loop processing pending queries sequentially.
        """
        logger.info("Centralized OllamaWorker active and waiting for request events...")
        try:
            while True:
                system_prompt, user_prompt, future = await self._queue.get()
                
                # If the future is already cancelled, skip
                if future.cancelled():
                    self._queue.task_done()
                    continue
                    
                try:
                    # Autodetect format requirements
                    format_json = "json" in system_prompt.lower() or "json" in user_prompt.lower()
                    
                    payload = {
                        "model": self._model_name,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "stream": False
                    }
                    if format_json:
                        payload["format"] = "json"
                        
                    payload_bytes = json.dumps(payload).encode("utf-8")
                    req = urllib.request.Request(
                        self._base_url,
                        data=payload_bytes,
                        headers={"Content-Type": "application/json"},
                        method="POST"
                    )
                    
                    # Execute synchronous connection roundtrip in thread pools
                    def _perform_call():
                        with urllib.request.urlopen(req, timeout=20.0) as resp:
                            return json.loads(resp.read().decode("utf-8"))
                            
                    result = await asyncio.to_thread(_perform_call)
                    content = result["message"]["content"].strip()
                    
                    # Process and parse output depending on formats
                    parsed_dict = None
                    if format_json:
                        try:
                            parsed_dict = json.loads(content)
                        except json.JSONDecodeError:
                            pass
                            
                    if parsed_dict is not None:
                        future.set_result(parsed_dict)
                    else:
                        future.set_result(content)
                        
                except Exception as e:
                    if not future.done():
                        future.set_exception(e)
                finally:
                    self._queue.task_done()
        except asyncio.CancelledError:
            logger.info("OllamaWorker loop cancelled successfully.")
