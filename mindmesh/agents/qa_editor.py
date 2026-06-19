# mindmesh/agents/qa_editor.py
"""
MindMesh Quality Assurance Editor Agent (Phase 14)
Validates report drafts against deterministic constraints and style polished reviews.
"""

import json
import time
import asyncio
import logging
from pathlib import Path
from mindmesh.agents.base import BaseAgent
from mindmesh.core.wiki_helper import append_wiki_entry

logger = logging.getLogger("mindmesh.agents.qa_editor")

class QAEditorAgent(BaseAgent):
    def __init__(self, agent_id, bus, token_authority, ollama_worker, wiki_index=None):
        super().__init__(agent_id, ["output.qa"], bus, token_authority, wiki_index)
        self.ollama_worker = ollama_worker

    def apply_retry_params(self, params: dict) -> None:
        pass

    async def process(self, message):
        payload = message.get("payload", {})
        cid = payload.get("correlation_id")
        path = Path(payload.get("draft_path", ""))
        rev = payload.get("revision_count", 0)

        if not path.exists():
            return await self.send_response(message, {"status": "reject", "error": "Draft not found"})

        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception as e:
            return await self.send_response(message, {"status": "reject", "error": f"Failed to read draft: {e}"})

        # 1. Deterministic Checks
        for req in ["## Summary", "## Risks", "## References"]:
            if req not in text:
                return await self.send_response(message, {"status": "reject", "error": f"Missing required section: {req}"})

        if any(len(line) > 80 for line in text.splitlines()):
            return await self.send_response(message, {"status": "reject", "error": "Line exceeds 80 characters"})

        for bad in ["guaranteed", "perfect", "revolutionary", "AI-powered"]:
            if bad in text.lower():
                return await self.send_response(message, {"status": "reject", "error": f"Prohibited keyword: {bad}"})

        # 2. LLM Polish & Revision Limit
        if rev >= 3:
            # Fix 1: Wiki Append using append_wiki_entry
            await asyncio.to_thread(
                append_wiki_entry,
                self.agent_id,
                {
                    "correlation_id": cid,
                    "error_type": "MaxRevisions",
                    "context": f"Document {cid} reached revision cap",
                    "resolution": "Human review required",
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "validation": "None"
                }
            )
            # Make sure we also update in-memory wiki_index if available
            if self.wiki_index is not None:
                self.wiki_index.setdefault("maxrevisions", []).append({
                    "agent_id": self.agent_id,
                    "correlation_id": cid,
                    "error_type": "MaxRevisions",
                    "context": f"Document {cid} reached revision cap",
                    "resolution": "Human review required",
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "validation": "None"
                })
            return await self.send_response(message, {"status": "reject", "error": "Max revisions reached", "human_review_required": True})

        edited_text = None
        try:
            res = await self.ollama_worker.enqueue(
                "Review the following text for professional tone and logical coherence. Return ONLY the edited Markdown text.",
                text,
                timeout=30.0
            )
            if isinstance(res, dict):
                edited_text = res.get("content", "")
            else:
                edited_text = str(res)
        except Exception as e:
            logger.warning("QAEditorAgent: OllamaWorker style polish failed, deploying dynamic fallback: %s", e)
            edited_text = text

        edited_text = edited_text.replace("```markdown", "").replace("```", "").strip()

        new_path = path.parent / f"{path.stem}_rev{rev+1}.md"
        try:
            with open(new_path, "w", encoding="utf-8") as f:
                f.write(edited_text)
        except Exception as e:
            return await self.send_response(message, {"status": "reject", "error": f"Failed to write revised draft: {e}"})

        await self.bus.send_message("orchestrator", {
            "sender": self.agent_id,
            "receiver": "orchestrator",
            "correlation_id": cid,
            "token": message.get("token"),
            "type": "doc.reviewed",
            "payload": {
                "correlation_id": cid,
                "draft_path": str(new_path),
                "revision_count": rev + 1
            }
        })
        return await self.send_response(message, {"status": "success", "draft_path": str(new_path), "revision_count": rev + 1})

