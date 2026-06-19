# mindmesh/core/wiki_helper.py
"""
MindMesh Wiki Storage & Extraction Engine (Phase 5)
Enhanced to parse and serialize runtime parameter override maps using standard JSON streams.
"""

import os
import json
import time

def append_wiki_entry(agent_id: str, entry: dict) -> None:
    """Writes historical error profiles along with actionable remediation configs to markdown files."""
    target_dir = os.path.join("mindmesh", "agents", agent_id)
    os.makedirs(target_dir, exist_ok=True)
    wiki_path = os.path.join(target_dir, "wiki.md")
    
    file_exists = os.path.exists(wiki_path)
    
    correlation_id = entry.get("correlation_id", "N/A")
    timestamp = entry.get("timestamp", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    error_type = entry.get("error_type", "unknown_error")
    context = entry.get("context", "No context provided").replace("\n", " ")
    resolution = entry.get("resolution", "Pending manual intervention")
    validation = entry.get("validation", "None")
    retry_params = entry.get("retry_params")
    
    with open(wiki_path, "a", encoding="utf-8") as f:
        if not file_exists:
            f.write(f"# {agent_id} Knowledge Wiki\n\n")
        f.write(f"### [ERROR_RESOLVED] Correlation ID: {correlation_id}\n")
        f.write(f"- **Timestamp:** {timestamp}\n")
        f.write(f"- **Error Type:** {error_type}\n")
        f.write(f"- **Context:** {context}\n")
        f.write(f"- **Resolution Strategy:** {resolution}\n")
        f.write(f"- **Validation:** {validation}\n")
        if retry_params is not None:
            f.write(f"- **Retry Params:** {json.dumps(retry_params)}\n")
        f.write("\n")

def parse_all_wikis(agent_ids: list[str]) -> dict:
    """Line-by-line file parser transforming structural markdown fields back into memory tracking maps."""
    index = {}
    for agent_id in agent_ids:
        wiki_path = os.path.join("mindmesh", "agents", agent_id, "wiki.md")
        if not os.path.exists(wiki_path):
            continue
            
        with open(wiki_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        current_entry = None
        for line in lines:
            line_str = line.strip()
            
            if line_str.startswith("### [ERROR_RESOLVED]"):
                if current_entry and "error_type" in current_entry:
                    err_key = current_entry["error_type"].lower().strip()
                    index.setdefault(err_key, []).append(current_entry)
                
                parts = line_str.split("Correlation ID:", 1)
                corr_id = parts[1].strip() if len(parts) > 1 else "N/A"
                current_entry = {
                    "agent_id": agent_id,
                    "correlation_id": corr_id,
                    "retry_params": None
                }
            elif current_entry is not None and line_str.startswith("- **"):
                parts = line_str.split(":**", 1)
                if len(parts) == 2:
                    key_part = parts[0].replace("- **", "").strip()
                    val_part = parts[1].strip()
                    
                    if key_part == "Timestamp":
                        current_entry["timestamp"] = val_part
                    elif key_part == "Error Type":
                        current_entry["error_type"] = val_part
                    elif key_part == "Context":
                        current_entry["context"] = val_part
                    elif key_part == "Resolution Strategy":
                        current_entry["resolution"] = val_part
                    elif key_part == "Validation":
                        current_entry["validation"] = val_part
                    elif key_part == "Retry Params":
                        try:
                            current_entry["retry_params"] = json.loads(val_part)
                        except Exception:
                            current_entry["retry_params"] = None

        if current_entry and "error_type" in current_entry:
            err_key = current_entry["error_type"].lower().strip()
            index.setdefault(err_key, []).append(current_entry)
            
    return index
