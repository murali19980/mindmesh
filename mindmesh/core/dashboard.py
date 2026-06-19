# mindmesh/core/dashboard.py
"""
MindMesh Local Web Observability Dashboard Server (Phase 8)
Exposes agent cluster topologies, live asset properties, and streams telemetry logs via SSE.
"""

import os
import json
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

def read_log_tail_chunk(file_path: str, last_position: int, remaining_buffer: str):
    """
    Executes raw file seeking and reading within a background thread executor.
    Buffers incomplete trailing string fragments to protect against partial JSON reads.
    """
    if not os.path.exists(file_path):
        return 0, [], ""

    with open(file_path, "r", encoding="utf-8") as f:
        f.seek(0, 2)
        current_end = f.tell()

        # Reset pointers if log files were cleared or re-allocated
        if last_position > current_end:
            last_position = 0
            remaining_buffer = ""

        f.seek(last_position)
        chunk = f.read(65536)
        if not chunk:
            return last_position, [], remaining_buffer

        updated_position = f.tell()
        combined_text = remaining_buffer + chunk
        raw_lines = combined_text.split("\n")

        if combined_text.endswith("\n"):
            new_buffer = ""
            completed_lines = [line.strip() for line in raw_lines if line.strip()]
        else:
            new_buffer = raw_lines[-1]
            completed_lines = [line.strip() for line in raw_lines[:-1] if line.strip()]

        return updated_position, completed_lines, new_buffer

def create_app() -> FastAPI:
    app = FastAPI(title="MindMesh Local Core Dashboard")

    @app.get("/api/assets/status")
    async def get_assets_status(request: Request):
        """Polls live, untampered properties straight from fleet worker memory boundaries."""
        agents = getattr(request.app.state, "agents", {})
        
        solar = agents.get("agent-solar-01")
        hydro = agents.get("agent-hydro-01")
        perimeter = agents.get("agent-perimeter-01")

        return {
            "assets": {
                "solar": {
                    "storage_kwh": getattr(solar, "storage_kwh", 0.0) if solar else 0.0,
                    "generation_kw": getattr(solar, "generation_kw", 0.0) if solar else 0.0,
                    "load_kw": getattr(solar, "load_kw", 0.0) if solar else 0.0,
                    "shedding": getattr(solar, "shedding", False) if solar else False
                },
                "hydrology": {
                    "valves": getattr(hydro, "valves", {}) if hydro else {},
                    "flow_rate": getattr(hydro, "flow_rate", 0.0) if hydro else 0.0,
                    "active_valve": getattr(hydro, "active_valve", "N/A") if hydro else "N/A"
                },
                "perimeter": {
                    "perimeter_breached": getattr(perimeter, "perimeter_breached", False) if perimeter else False,
                    "last_heartbeat": getattr(perimeter, "last_heartbeat", None) if perimeter else None
                }
            }
        }

    @app.get("/api/mesh/topology")
    async def get_mesh_topology(request: Request):
        """Returns the registration capabilities and live circuit status of every active mesh node."""
        agents = getattr(request.app.state, "agents", {})
        topology_list = []

        for agent_id, agent_instance in agents.items():
            circuit_state = "CLOSED"
            if hasattr(agent_instance, "circuit_breaker"):
                circuit_state = agent_instance.circuit_breaker.state

            topology_list.append({
                "agent_id": agent_id,
                "capabilities": getattr(agent_instance, "capabilities", []),
                "circuit_state": circuit_state
            })

        return {"topology": topology_list}

    @app.post("/api/vault/decrypt")
    async def post_vault_decrypt(request: Request):
        """Decrypts and unpacks a symmetrically sealed archive block using the DataVault key."""
        try:
            encrypted_payload = await request.json()
            vault = request.app.state.vault
            decrypted_raw = vault.decrypt(encrypted_payload)
            return {"status": "success", "report": json.loads(decrypted_raw)}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    @app.get("/api/telemetry/stream")
    async def stream_telemetry(request: Request, replay: bool = False):
        """Establishes an asynchronous server-sent event channel tailing the JSONL activities."""
        async def telemetry_generator():
            file_path = "mindmesh_activity.jsonl"
            current_position = 0
            line_buffer = ""
            initialized = False
            running_loop = asyncio.get_running_loop()

            while True:
                if not initialized:
                    if os.path.exists(file_path):
                        if not replay:
                            current_position = os.path.getsize(file_path)
                        initialized = True
                    else:
                        await asyncio.sleep(0.5)
                        continue

                # Offload blocking file system checks to avoid asynchronous thread loop locks
                current_position, lines, line_buffer = await running_loop.run_in_executor(
                    None, read_log_tail_chunk, file_path, current_position, line_buffer
                )

                for line in lines:
                    try:
                        json.loads(line)  # Enforce raw data structural verification pass
                        yield f"data: {line}\n\n"
                    except ValueError:
                        continue

                await asyncio.sleep(0.3)

        return StreamingResponse(telemetry_generator(), media_type="text/event-stream")

    return app
