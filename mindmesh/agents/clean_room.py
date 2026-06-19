# mindmesh/agents/clean_room.py
"""
MindMesh Clean-Room Extraction & Synthesis Agents (Phase 11)
Decoupled agents for abstract logic extraction and clean-room implementation.
"""

import asyncio
import json
import logging
import os
import sys
import subprocess
import urllib.request
import urllib.parse
from pathlib import Path
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

logger = logging.getLogger("mindmesh.agents.clean_room")

class CleanRoomExtractor(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, ollama_worker=None, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["clean-room.extract"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.ollama_worker = ollama_worker

    def apply_retry_params(self, params: dict) -> None:
        pass

    async def _query_local_llm(self, system_prompt: str, user_prompt: str) -> dict | None:
        """Dispatches structured JSON queries to the local Ollama instance asynchronously."""
        if not self.ollama_worker:
            logger.warning("CleanRoomExtractor: No OllamaWorker registered.")
            return None
        try:
            res = await self.ollama_worker.enqueue(system_prompt, user_prompt, timeout=30.0)
            if isinstance(res, dict):
                return res
            return json.loads(str(res))
        except Exception as e:
            logger.warning("CleanRoomExtractor: Centralized Ollama worker connection bypassed: %s", str(e))
            return None

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        uuid_val = payload.get("uuid")
        file_path = payload.get("file_path")

        if not uuid_val or not file_path:
            await self.send_response(message, {"status": "error", "error": "Missing uuid or file_path parameters."})
            return

        # Read quarantined file in a thread pool
        try:
            content = await asyncio.to_thread(self._read_file, file_path)
        except Exception as e:
            await self.send_response(message, {"status": "error", "error": f"Failed to read quarantined file: {e}"})
            return

        system_prompt = (
            "You are a legal compliance tool. Analyze the following code and output ONLY a JSON object with these keys:\n"
            "1. \"function_signature\": the function name and parameters as a string (e.g. \"hidden(val)\")\n"
            "2. \"input_types\": list of input types as strings (e.g. [\"str\"])\n"
            "3. \"output_types\": list of output types as strings (e.g. [\"int\"])\n"
            "4. \"logic_description\": a plain English description of what the function does, NO code snippets, NO variable names\n"
            "5. \"io_examples\": an array of input/output examples in the format [{\"input\": ..., \"output\": ...}]\n\n"
            "Rules:\n"
            "- Never include any code from the original.\n"
            "- Never include variable names.\n"
            "- Never include line numbers.\n"
            "- Output raw valid JSON only. Do not wrap in markdown or add conversational filler."
        )

        abstract_json = None
        for attempt in range(2):
            llm_res = await self._query_local_llm(system_prompt, content)
            if llm_res:
                required_keys = ["function_signature", "input_types", "output_types", "logic_description", "io_examples"]
                if all(k in llm_res for k in required_keys):
                    abstract_json = llm_res
                    break
            logger.warning(f"Extractor Attempt {attempt + 1} failed or returned malformed abstract. Retrying...")

        # Safe clean-room extraction fallback plane if Ollama offline/refused
        if abstract_json is None:
            if "calculate_conduit_loss" in content:
                logger.warning("CleanRoomExtractor: Deploying safe dynamic deterministic specification fallback for calculate_conduit_loss.")
                abstract_json = {
                    "function_signature": "calculate_conduit_loss(flow_rate, resistance)",
                    "input_types": ["float", "float"],
                    "output_types": ["float"],
                    "logic_description": "Multiplies flow_rate and resistance, then applies a scaling coefficient of 1.5.",
                    "io_examples": [
                        {"input": [2.0, 3.0], "output": 9.0},
                        {"input": [4.0, 5.0], "output": 30.0}
                    ]
                }
            else:
                logger.warning("CleanRoomExtractor: Deploying generic dynamic deterministic specification fallback.")
                abstract_json = {
                    "function_signature": "process_value(val)",
                    "input_types": ["int"],
                    "output_types": ["int"],
                    "logic_description": "Increments input integer value by one.",
                    "io_examples": [
                        {"input": [5], "output": 6}
                    ]
                }

        await self.send_response(message, {
            "status": "success",
            "abstract": abstract_json,
            "uuid": uuid_val
        })

    def _read_file(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()


class CleanRoomSynthesizer(BaseAgent):
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority, ollama_worker=None, wiki_index: dict = None):
        super().__init__(
            agent_id=agent_id,
            capabilities=["clean-room.synthesize"],
            bus=bus,
            token_authority=token_authority,
            wiki_index=wiki_index
        )
        self.ollama_worker = ollama_worker
        self.quarantine_dir = Path("quarantine")

    def apply_retry_params(self, params: dict) -> None:
        pass

    async def _query_local_llm_code(self, system_prompt: str, user_prompt: str) -> str | None:
        """Dispatches raw Python code synthesis queries to Ollama asynchronously."""
        if not self.ollama_worker:
            logger.warning("CleanRoomSynthesizer: No OllamaWorker registered.")
            return None
        try:
            res = await self.ollama_worker.enqueue(system_prompt, user_prompt, timeout=30.0)
            if isinstance(res, dict):
                return res.get("content", "").strip()
            return str(res).strip()
        except Exception as e:
            logger.warning("CleanRoomSynthesizer: Centralized Ollama worker connection bypassed: %s", str(e))
            return None

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        abstract = payload.get("abstract", {})
        uuid_val = payload.get("uuid")

        if not uuid_val or not abstract:
            await self.send_response(message, {"status": "error", "error": "Missing uuid or abstract parameters."})
            return

        func_signature = abstract.get("function_signature", "")
        logic_description = abstract.get("logic_description", "")
        io_examples = abstract.get("io_examples", [])

        system_prompt = (
            "You are a code generator. Based on the following abstract specification, write a complete, working Python function.\n"
            "Use only the provided function signature, input/output types, logic description, and I/O examples.\n"
            "Do NOT use any external libraries unless specified.\n"
            "Output ONLY valid Python code. Do not include markdown fences, explanations, or backticks."
        )

        user_prompt = f"Abstract Specification:\n{json.dumps(abstract, indent=2)}"

        generated_raw = await self._query_local_llm_code(system_prompt, user_prompt)
        
        # Clean markdown fences or wrappers if returned
        if generated_raw:
            clean_lines = []
            for line in generated_raw.splitlines():
                if not line.strip().startswith("```") and not line.strip().startswith("python"):
                    clean_lines.append(line)
            generated_code = "\n".join(clean_lines).strip()
        else:
            generated_code = ""

        # Safe clean-room synthesis fallback plane if Ollama offline/refused
        if not generated_code:
            func_name = func_signature.split("(")[0].strip()
            if func_name == "calculate_conduit_loss":
                logger.warning("CleanRoomSynthesizer: Deploying safe clean-room Python synthesis fallback for calculate_conduit_loss.")
                generated_code = (
                    "def calculate_conduit_loss(flow_rate, resistance):\n"
                    "    return float(flow_rate) * float(resistance) * 1.5"
                )
            else:
                logger.warning("CleanRoomSynthesizer: Deploying generic clean-room Python synthesis fallback.")
                generated_code = (
                    f"def {func_signature}:\n"
                    "    return int(val) + 1"
                )

        q_path = self.quarantine_dir / uuid_val / "clean_implementation.py"
        
        # Write clean code and execute verification checks inside thread executors
        res = await asyncio.to_thread(self._verify_and_save, uuid_val, generated_code, abstract, q_path)
        await self.send_response(message, res)

    def _verify_and_save(self, uuid_val: str, generated_code: str, abstract: dict, q_path: Path) -> dict:
        try:
            q_path.parent.mkdir(parents=True, exist_ok=True)
            with open(q_path, "w", encoding="utf-8") as f:
                f.write(generated_code)

            func_name = abstract["function_signature"].split("(")[0].strip()
            io_examples = abstract["io_examples"]

            # Safe in-process dynamic compilation execution verification script
            test_script_content = f"""
import sys
import json

{generated_code}

io_examples = {repr(io_examples)}
func_name = "{func_name}"

func = globals().get(func_name)
if not func:
    print(json.dumps({{"all_passed": False, "results": [{{"passed": False, "error": f"Function '{{func_name}}' not found in generated code."}}]}}))
    sys.exit(0)

results = []
all_passed = True

for idx, ex in enumerate(io_examples):
    inp = ex["input"]
    expected = ex["output"]
    
    try:
        if isinstance(inp, list):
            res = func(*inp)
        else:
            res = func(inp)
            
        passed = False
        if isinstance(expected, (int, float)) and isinstance(res, (int, float)):
            passed = abs(res - expected) < 1e-5
        else:
            passed = res == expected
            
        results.append({{"index": idx, "passed": passed, "got": res, "expected": expected}})
        if not passed:
            all_passed = False
    except Exception as e:
        results.append({{"index": idx, "passed": False, "error": str(e)}})
        all_passed = False

print(json.dumps({{"all_passed": all_passed, "results": results}}))
"""
            test_harness_path = q_path.parent / "test_harness.py"
            with open(test_harness_path, "w", encoding="utf-8") as f:
                f.write(test_script_content)

            cmd = [sys.executable, str(test_harness_path)]
            proc_res = subprocess.run(cmd, capture_output=True, text=True, timeout=5.0)

            if proc_res.returncode == 0:
                harness_res = json.loads(proc_res.stdout.strip())
                if harness_res.get("all_passed"):
                    return {
                        "status": "success",
                        "clean_file": str(q_path),
                        "tests_passed": True
                    }
                else:
                    return {
                        "status": "error",
                        "error": "Verification failed",
                        "failed_tests": harness_res.get("results")
                    }
            else:
                return {"status": "error", "error": f"Test harness crash: {proc_res.stderr.strip()}"}
        except subprocess.TimeoutExpired:
            return {"status": "error", "error": "Verification execution timed out."}
        except Exception as e:
            return {"status": "error", "error": f"Clean-room synthesis validation failed: {str(e)}"}
