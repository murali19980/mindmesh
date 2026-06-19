# e:\Mindmesh\mindmesh\agents\math_solver.py
"""
MindMesh Math Solver Agent (Phase 2)
Upgraded to support Windows-friendly subprocess isolation flags.
"""

import os
import sys
import tempfile
import subprocess
import logging
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus

logger = logging.getLogger("mindmesh.agents.math_solver")

class MathSolver(BaseAgent):
    """
    Agent capable of performing high-precision mathematical calculations.
    Uses safe subprocess isolation routines to process calculations.
    """
    def __init__(self, agent_id: str, bus: MessageBus, token_authority):
        super().__init__(
            agent_id=agent_id,
            capabilities=["math.execute"],
            bus=bus,
            token_authority=token_authority
        )

    async def process(self, message: dict) -> None:
        """
        Extracts execution payload and runs it within a temporary sandbox subprocess.
        Incorporates Windows Process Group isolation to protect processing loops.
        """
        payload = message.get("payload", {})
        expression = payload.get("expression")

        if not expression:
            await self.send_response(message, {
                "status": "error",
                "error": "Missing expression parameter in math payload."
            })
            return

        logger.info("Agent %s: processing math expression: '%s'", self.agent_id, expression)

        # 1. Prepare sandboxed script template content
        script_content = """import math
import sys

if len(sys.argv) < 2:
    print("Error: Missing math expression argument.", file=sys.stderr)
    sys.exit(1)

expr = sys.argv[1]

# Restrict standard namespace builtins to block arbitrary execution hooks
allowed_builtins = {
    "abs": abs, "round": round, "min": min, "max": max, "sum": sum,
    "pow": pow, "len": len, "float": float, "int": int
}
allowed = {"__builtins__": allowed_builtins, "math": math}

try:
    # Safely evaluate mathematical expressions
    result = eval(expr, allowed)
    print(result)
except Exception as e:
    print(f"Evaluation Error: {e}", file=sys.stderr)
    sys.exit(1)
"""

        # 2. Write the execution script into an ephemeral file
        tmp_file = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8")
        tmp_file_path = tmp_file.name
        
        try:
            tmp_file.write(script_content)
            tmp_file.close()  # Close handle so subprocess can access the file cleanly on Windows

            # Define Windows-friendly Process Group isolation parameters
            creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0

            # 3. Execute script inside standard Python runner under strict limits
            process_run = subprocess.run(
                [sys.executable, tmp_file_path, expression],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=creationflags
            )

            # 4. Handle results
            if process_run.returncode == 0:
                stdout_cleaned = process_run.stdout.strip()
                try:
                    if '.' in stdout_cleaned:
                        numeric_result = float(stdout_cleaned)
                    else:
                        numeric_result = int(stdout_cleaned)
                except ValueError:
                    numeric_result = stdout_cleaned
                
                await self.send_response(message, {
                    "status": "success",
                    "result": numeric_result
                })
            else:
                stderr_cleaned = process_run.stderr.strip()
                await self.send_response(message, {
                    "status": "error",
                    "error": stderr_cleaned or "Unknown execution failure inside sandbox subprocess."
                })

        except subprocess.TimeoutExpired:
            logger.error("Sandbox execution timeout for expression: %s", expression)
            await self.send_response(message, {
                "status": "error",
                "error": "Execution exceeded safe running timeout of 5 seconds."
            })
        except Exception as e:
            logger.error("Failed to run sandbox math processor: %s", e)
            await self.send_response(message, {
                "status": "error",
                "error": f"Failsafe sandbox execution crash: {str(e)}"
            })
        finally:
            # 5. Guaranteed cleanup of execution scripts to prevent pollution
            if os.path.exists(tmp_file_path):
                try:
                    os.unlink(tmp_file_path)
                except Exception as clean_err:
                    logger.warning("Failed to clean up temporary math script: %s", clean_err)
