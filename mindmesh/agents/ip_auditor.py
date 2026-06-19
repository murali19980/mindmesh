# mindmesh/agents/ip_auditor.py
"""
MindMesh IP & License Compliance Auditor Agent (Phase 11)
Performs tiered license scanning, quarantines restricted materials, and triggers clean-room pipelines.
"""

import asyncio
import os
import json
import uuid
import re
import hashlib
import time
import logging
from pathlib import Path
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

logger = logging.getLogger("mindmesh.agents.ip_auditor")

class IPAuditor(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["compliance.audit"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.quarantine_dir = Path("quarantine")
        self.quarantine_dir.mkdir(exist_ok=True)
        self.audit_log = Path("audit_log.jsonl")

    def apply_retry_params(self, params: dict) -> None:
        pass

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        action = payload.get("action")

        if action == "scan_file":
            await self._handle_scan(message)
        elif action == "human_override":
            await self._handle_override(message)
        else:
            await self.send_response(message, {"status": "error", "error": f"Unknown action: {action}"})

    async def _handle_scan(self, message: dict) -> None:
        payload = message["payload"]
        file_path = payload.get("file_path", "")
        content = payload.get("content", "")

        # Regex mapping SPDX and common license header patterns
        licenses = {
            "MIT": r"MIT|The MIT License",
            "APACHE": r"Apache License|Apache-2\.0",
            "BSD": r"BSD License|BSD-3-Clause|BSD-2-Clause",
            "PUBLIC_DOMAIN": r"Public Domain|CC0",
            "GPL": r"GPL|General Public License|GPL-2\.0|GPL-3\.0",
            "AGPL": r"AGPL|Affero General Public License",
            "LGPL": r"LGPL|Lesser General Public License",
            "MPL": r"MPL|Mozilla Public License",
            "CC-BY-NC": r"CC-BY-NC",
            "CC-BY-SA": r"CC-BY-SA",
            "PROPRIETARY": r"Proprietary|All rights reserved"
        }

        detected = "UNKNOWN"
        for name, pattern in licenses.items():
            if re.search(pattern, content, re.IGNORECASE):
                detected = name
                break

        # Tiered classification logic
        if detected in ["MIT", "APACHE", "BSD", "PUBLIC_DOMAIN"]:
            tier = "permissive"
            action_type = "allow"
        elif detected in ["GPL", "AGPL", "LGPL", "MPL", "CC-BY-NC", "CC-BY-SA", "PROPRIETARY"]:
            tier = "restrictive"
            action_type = "quarantine"
        else:
            tier = "unknown"
            action_type = "quarantine_await_human"

        uuid_val = str(uuid.uuid4())
        
        if action_type.startswith("quarantine"):
            # Move file / write content to quarantine in a thread pool to avoid event loop locks
            await asyncio.to_thread(self._quarantine_file, uuid_val, file_path, content, detected, tier)

            if tier == "restrictive":
                # Publish the bus event indicating clean room required
                clean_msg = {
                    "sender": self.agent_id,
                    "receiver": "orchestrator",
                    "correlation_id": str(uuid.uuid4()),
                    "token": message.get("token"),
                    "type": "clean-room.required",
                    "payload": {"uuid": uuid_val, "file_path": str(self.quarantine_dir / uuid_val / "original.bin")}
                }
                await self.bus.send_message("orchestrator", clean_msg)

        # Log audit details synchronously in thread executor
        await asyncio.to_thread(self._log_audit, uuid_val, file_path, detected, tier, action_type)

        await self.send_response(message, {
            "status": "success",
            "tier": tier,
            "action": action_type,
            "uuid": uuid_val,
            "license_detected": detected
        })

    def _quarantine_file(self, uuid_val: str, file_path: str, content: str, license_name: str, tier: str) -> None:
        q_path = self.quarantine_dir / uuid_val
        q_path.mkdir(parents=True, exist_ok=True)

        original_file = q_path / "original.bin"
        with open(original_file, "w", encoding="utf-8") as f:
            f.write(content)

        file_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        metadata = {
            "original_path": file_path,
            "license": license_name,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "hash": file_hash,
            "tier": tier
        }
        
        with open(q_path / "metadata.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        # Safely remove the original "dirty" file from source location to enforce clean quarantine segregation
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                logger.warning(f"Failed to delete original dirty file: {e}")

    def _log_audit(self, uuid_val: str, file_path: str, license_name: str, tier: str, action: str) -> None:
        log_entry = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "uuid": uuid_val,
            "file_path": file_path,
            "license_detected": license_name,
            "tier": tier,
            "action": action
        }
        with open(self.audit_log, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")

    async def _handle_override(self, message: dict) -> None:
        payload = message["payload"]
        uuid_val = payload.get("uuid")
        new_tier = payload.get("new_tier")

        q_path = self.quarantine_dir / str(uuid_val)
        metadata_file = q_path / "metadata.json"
        original_bin = q_path / "original.bin"

        if not q_path.exists() or not metadata_file.exists() or not original_bin.exists():
            await self.send_response(message, {"status": "error", "error": f"Quarantine record {uuid_val} not found."})
            return

        # Handle file reclassification and restoration
        res = await asyncio.to_thread(self._execute_override, metadata_file, original_bin, new_tier)
        if res.get("status") == "success":
            await self.send_response(message, {
                "status": "success",
                "action": "restored" if new_tier == "permissive" else "updated",
                "original_path": res.get("original_path")
            })
        else:
            await self.send_response(message, res)

    def _execute_override(self, metadata_file: Path, original_bin: Path, new_tier: str) -> dict:
        try:
            with open(metadata_file, "r", encoding="utf-8") as f:
                metadata = json.load(f)

            metadata["tier"] = new_tier
            metadata["overridden"] = True
            
            with open(metadata_file, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2)

            original_path = metadata.get("original_path")

            if new_tier == "permissive" and original_path:
                with open(original_bin, "r", encoding="utf-8") as f:
                    content = f.read()

                # Restore the clean file back to its source location
                orig_dir = os.path.dirname(original_path)
                if orig_dir:
                    os.makedirs(orig_dir, exist_ok=True)
                with open(original_path, "w", encoding="utf-8") as f:
                    f.write(content)
                
                return {"status": "success", "original_path": original_path}
            
            return {"status": "success", "original_path": original_path}
        except Exception as e:
            return {"status": "error", "error": f"Override operation failed: {str(e)}"}
