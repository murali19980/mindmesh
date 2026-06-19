# mindmesh/agents/web_scraper.py
"""
MindMesh Web Scraper Agent (Phase 5)
Upgraded to incorporate active configuration overwrites and custom test fault injection paths.
"""

import urllib.request
import urllib.parse
import urllib.error
import socket
import ipaddress
import logging
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus

logger = logging.getLogger("mindmesh.web_scraper")

class WebScraper(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority, wiki_index: dict = None, data_vault = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["web.scrape"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.data_vault = data_vault
        self.timeout = 5  # Operational latency threshold defaults

    def apply_retry_params(self, params: dict) -> None:
        """Interceptors runtime configurations to alter timeout fields dynamically."""
        super().apply_retry_params(params)
        if "timeout" in params:
            self.timeout = int(params["timeout"])
            logger.info("Agent %s: Timeout adjusted dynamically to %d seconds.", self.agent_id, self.timeout)

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        
        # Enforce deterministic testing configurations
        if payload.get("test_fault"):
            raise RuntimeError("Simulated fault for circuit breaker test")
        if payload.get("test_error"):
            raise TimeoutError("Simulated timeout for wiki test")
            
        url = payload.get("url")
        if not url:
            await self.send_response(message, {"status": "error", "error": "Missing url configuration values."})
            return

        try:
            parsed_url = urllib.parse.urlparse(url)
            hostname = parsed_url.hostname
            if not hostname:
                await self.send_response(message, {"status": "error", "error": "Invalid target routing metadata URL."})
                return

            addr_info = socket.getaddrinfo(hostname, None)
            resolved_ip = addr_info[0][4][0]
            
            if ipaddress.ip_address(resolved_ip).is_private:
                await self.send_response(message, {"status": "error", "error": "SSRF block: private IP"})
                return

            req = urllib.request.Request(url, headers={"User-Agent": "MindMesh/1.0"})
            
            # Pass the mutable localized config attribute handler
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                status_code = response.getcode()
                raw_bytes = response.read(100 * 1024)
                text_content = raw_bytes.decode('utf-8', errors='ignore')
                
                if self.data_vault:
                    import uuid
                    import json
                    from pathlib import Path
                    vault_uuid = str(uuid.uuid4())
                    
                    # Encrypt and store raw scraped text in the data lake
                    encrypted_raw = self.data_vault.encrypt(text_content)
                    data_lake = Path("data_lake")
                    data_lake.mkdir(exist_ok=True)
                    file_path = data_lake / f"{vault_uuid}.enc"
                    with open(file_path, "w", encoding="utf-8") as f:
                        json.dump(encrypted_raw, f)
                        
                    # --- FIX: Prevent infinite loop on invalid tokens ---
                    if not self.token_authority.verify_token(message.get("token"), "processing.cleanse"):
                        logger.error(f"Agent {self.agent_id}: Unauthorized token for capability 'processing.cleanse'. Aborting to prevent loop.")
                        await self.send_response(message, {"status": "error", "error": "Unauthorized: Invalid Token"})
                        return
                    # ----------------------------------------------------

                    # Queue the background cleansing operation
                    cleanse_msg = {
                        "sender": self.agent_id,
                        "receiver": "agent-cleanser-01",
                        "correlation_id": message.get("correlation_id", "N/A"),
                        "token": message.get("token"),
                        "type": "processing.cleanse",
                        "payload": {
                            "vault_uuid": vault_uuid,
                            "url": url,
                            "file_path": str(file_path)
                        }
                    }
                    await self.bus.send_message("agent-cleanser-01", cleanse_msg)
                    
                    # Immediately respond to original requestor to remain non-blocking
                    await self.send_response(message, {
                        "status": "success",
                        "status_code": status_code,
                        "vault_uuid": vault_uuid,
                        "message": "Raw data queued for cleansing."
                    })
                else:
                    # Fallback compatibility mode for Phase 5 tests
                    await self.send_response(message, {
                        "status": "success", "status_code": status_code, "text": text_content[:500]
                    })

        except Exception as e:
            if type(e).__name__ in ["TimeoutError", "HTTPError", "URLError", "gaierror"]:
                await self.send_response(message, {"status": "error", "error": str(e)})
            else:
                raise e
