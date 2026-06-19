# mindmesh/agents/doc_factory.py
"""
MindMesh Document Assembly Agent (Phase 14)
Aggregates Markdown fragments and finalizes master Markdown reports after verifying required sections.
"""

import logging
from pathlib import Path
from mindmesh.agents.base import BaseAgent

logger = logging.getLogger("mindmesh.agents.doc_factory")

class DocFactoryAgent(BaseAgent):
    def __init__(self, agent_id, bus, token_authority, wiki_index=None):
        super().__init__(agent_id, ["output.doc_factory"], bus, token_authority, wiki_index)
        self.drafts = {}
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)
        self.required_sections = {"Summary", "Risks", "References"}

    def apply_retry_params(self, params: dict) -> None:
        pass

    async def process(self, message):
        payload = message.get("payload", {})
        cid = payload.get("correlation_id")
        if not cid:
            return await self.send_response(message, {"status": "error", "error": "Missing correlation_id"})

        if cid not in self.drafts:
            self.drafts[cid] = {"fragments": [], "collected_sections": set()}

        ftype = payload.get("fragment_type")
        content = payload.get("content", "")

        # Store fragment
        self.drafts[cid]["fragments"].append(f"## {ftype}\n{content}\n")
        self.drafts[cid]["collected_sections"].add(ftype)

        # Finalize logic
        if payload.get("finalize", False):
            missing = self.required_sections - self.drafts[cid]["collected_sections"]
            if missing:
                await self.bus.send_message("orchestrator", {
                    "sender": self.agent_id,
                    "receiver": "orchestrator",
                    "correlation_id": message.get("correlation_id", "N/A"),
                    "token": message.get("token"),
                    "type": "doc.draft_incomplete",
                    "payload": {"correlation_id": cid, "missing": list(missing)}
                })
                return await self.send_response(message, {"status": "incomplete", "missing_sections": list(missing)})

            # Overwrite check constraint
            path = self.output_dir / f"{cid}.md"
            overwrite = payload.get("overwrite", False)
            if path.exists() and not overwrite:
                return await self.send_response(message, {"status": "error", "error": f"Finalized draft at '{path}' already exists and overwrite is False."})

            # Compile Markdown
            title = f"# Report: {cid}\n"
            full_text = title + "\n".join(self.drafts[cid]["fragments"])
            with open(path, "w", encoding="utf-8") as f:
                f.write(full_text)

            del self.drafts[cid]
            return await self.send_response(message, {"status": "success", "draft_path": str(path)})

        await self.send_response(message, {"status": "fragment_stored"})
