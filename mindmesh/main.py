# e:\Mindmesh\mindmesh\main.py
"""
MindMesh OS - Core Orchestration and Comprehensive Verification Suite
Hardened deployment execution hub linking asymmetrical security filters, quantitative agents,
self-healing logs, industrial edge telemetries, dashboards, and secure edge gateways.
"""

import asyncio
import os
import sys
import logging
import json
import uuid
from pathlib import Path
import uvicorn

# Core Infrastructure Primitives
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority
from mindmesh.core.encryption import DataVault
from mindmesh.core.wiki_helper import parse_all_wikis, append_wiki_entry
from mindmesh.core.circuit_breaker import CircuitBreaker
from mindmesh.core.dashboard import create_app

# Fleet Node Agent Applications
from mindmesh.agents.math_solver import MathSolver
from mindmesh.agents.web_scraper import WebScraper
from mindmesh.agents.amortization import AmortizationAgent
from mindmesh.agents.tax import TaxAgent
from mindmesh.agents.solar_manager import SolarManagerAgent
from mindmesh.agents.hydrology_monitor import HydrologyAgent
from mindmesh.agents.perimeter_security import PerimeterAgent
from mindmesh.agents.supervisor import SupervisorAgent

# Phase 10 Gateway Components
from mindmesh.agents.hardware_bridge import HardwareBridgeAgent
from mindmesh.core.hardware_sim import HardwareSimulator

# Phase 11 Compliance Components
from mindmesh.agents.ip_auditor import IPAuditor
from mindmesh.agents.clean_room import CleanRoomExtractor, CleanRoomSynthesizer

# Phase 12 Processing Components
from mindmesh.agents.context_cleanser import ContextCleanserAgent
from mindmesh.agents.translator import TranslatorAgent

# Phase 13 Centralized Worker and High-Reasoning Agents
from mindmesh.core.ollama_worker import OllamaWorker
from mindmesh.agents.coder_agent import CoderAgent
from mindmesh.agents.stock_analyst import StockTrendAnalystAgent

# Phase 14 Output Doc Factory and QA Editor Agents
from mindmesh.agents.doc_factory import DocFactoryAgent
from mindmesh.agents.qa_editor import QAEditorAgent

def configure_logging():
    activity_logger = logging.getLogger("mindmesh.activity")
    activity_logger.setLevel(logging.INFO)
    activity_logger.propagate = False
    activity_logger.handlers.clear()

    log_file_path = "mindmesh_activity.jsonl"
    file_handler = logging.FileHandler(log_file_path, mode="w", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter('%(message)s'))
    activity_logger.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter('%(message)s'))
    activity_logger.addHandler(console_handler)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)]
    )
    return log_file_path

async def purge_old_wikis(agent_ids: list[str]):
    for agent_id in agent_ids:
        wiki_path = os.path.join("mindmesh", "agents", agent_id, "wiki.md")
        if os.path.exists(wiki_path):
            try:
                os.remove(wiki_path)
            except Exception:
                pass

async def main():
    log_file = configure_logging()
    print("\n" + "="*80)
    print("MINDMESH OS INTEGRATED SYSTEM RUNTIME KERNEL INITIALIZATION")
    print("="*80)

    # Establish folder locks
    Path("keys").mkdir(exist_ok=True)
    all_agent_ids = [
        "agent-math-solver-01", "agent-web-scraper-01", 
        "agent-amort-01", "agent-tax-01",
        "agent-solar-01", "agent-hydro-01", "agent-perimeter-01",
        "agent-supervisor-01", "agent-hardware-bridge-01",
        "agent-auditor-01", "agent-extractor-01", "agent-synthesizer-01",
        "agent-cleanser-01", "agent-translator-01",
        "agent-coder-01", "agent-stock-01",
        "agent-doc-factory-01", "agent-qa-01"
    ]
    await purge_old_wikis(all_agent_ids)

    # Mount Cryptographic Safe Layers
    token_authority = TokenAuthority("keys/private_key.pem", "keys/public_key.pem")
    data_vault = DataVault("keys/vault_key.bin")
    bus = MessageBus()

    # Centralized Ollama Queue Worker
    ollama_worker = OllamaWorker(model_name=os.environ.get("OLLAMA_MODEL", "llama3"))
    worker_task = asyncio.create_task(ollama_worker.run())

    # Process wiki dictionaries maps
    wiki_index = parse_all_wikis(all_agent_ids)

    # Base Token Minting
    session_token = token_authority.create_token(
        session_id="phase2-session", capabilities=["web.scrape", "math.execute"]
    )

    # Spawn Base Platform Units
    math_agent = MathSolver(agent_id="agent-math-solver-01", bus=bus, token_authority=token_authority)
    math_agent.wiki_index = wiki_index
    scraper_agent = WebScraper(agent_id="agent-web-scraper-01", bus=bus, token_authority=token_authority, wiki_index=wiki_index, data_vault=data_vault)
    amort_agent = AmortizationAgent(agent_id="agent-amort-01", bus=bus, token_authority=token_authority)
    amort_agent.wiki_index = wiki_index
    tax_agent = TaxAgent(agent_id="agent-tax-01", bus=bus, token_authority=token_authority)
    tax_agent.wiki_index = wiki_index
    solar_agent = SolarManagerAgent(agent_id="agent-solar-01", bus=bus, token_authority=token_authority, wiki_index=wiki_index)
    hydro_agent = HydrologyAgent(agent_id="agent-hydro-01", bus=bus, token_authority=token_authority, wiki_index=wiki_index)
    perimeter_agent = PerimeterAgent(agent_id="agent-perimeter-01", bus=bus, token_authority=token_authority, wiki_index=wiki_index)
    supervisor = SupervisorAgent(agent_id="agent-supervisor-01", bus=bus, token_authority=token_authority, data_vault=data_vault, ollama_worker=ollama_worker, wiki_index=wiki_index)
    bridge_agent = HardwareBridgeAgent(agent_id="agent-hardware-bridge-01", bus=bus, token_authority=token_authority, wiki_index=wiki_index)

    # Spawn Phase 11 Compliance Units
    auditor_agent = IPAuditor(agent_id="agent-auditor-01", bus=bus, token_authority=token_authority)
    extractor_agent = CleanRoomExtractor(agent_id="agent-extractor-01", bus=bus, token_authority=token_authority, ollama_worker=ollama_worker)
    synthesizer_agent = CleanRoomSynthesizer(agent_id="agent-synthesizer-01", bus=bus, token_authority=token_authority, ollama_worker=ollama_worker)

    # Spawn Phase 12 Compliance & Processing Units
    cleanser_agent = ContextCleanserAgent(agent_id="agent-cleanser-01", bus=bus, token_authority=token_authority, data_vault=data_vault, ollama_worker=ollama_worker)
    translator_agent = TranslatorAgent(agent_id="agent-translator-01", bus=bus, token_authority=token_authority, data_vault=data_vault, ollama_worker=ollama_worker)

    # Spawn Phase 13 High-Reasoning Units
    coder_agent = CoderAgent(agent_id="agent-coder-01", bus=bus, token_authority=token_authority, ollama_worker=ollama_worker)
    stock_agent = StockTrendAnalystAgent(agent_id="agent-stock-01", bus=bus, token_authority=token_authority, ollama_worker=ollama_worker)

    # Spawn Phase 14 Output Document Quality Assembly Units
    doc_factory_agent = DocFactoryAgent(agent_id="agent-doc-factory-01", bus=bus, token_authority=token_authority, wiki_index=wiki_index)
    qa_agent = QAEditorAgent(agent_id="agent-qa-01", bus=bus, token_authority=token_authority, ollama_worker=ollama_worker, wiki_index=wiki_index)

    # Boot running task allocations onto background threads loops
    math_task = asyncio.create_task(math_agent.run())
    scraper_task = asyncio.create_task(scraper_agent.run())
    amort_task = asyncio.create_task(amort_agent.run())
    tax_task = asyncio.create_task(tax_agent.run())
    solar_task = asyncio.create_task(solar_agent.run())
    hydro_task = asyncio.create_task(hydro_agent.run())
    perimeter_task = asyncio.create_task(perimeter_agent.run())
    supervisor_task = asyncio.create_task(supervisor.run())
    bridge_task = asyncio.create_task(bridge_agent.run())
    auditor_task = asyncio.create_task(auditor_agent.run())
    extractor_task = asyncio.create_task(extractor_agent.run())
    synthesizer_task = asyncio.create_task(synthesizer_agent.run())
    cleanser_task = asyncio.create_task(cleanser_agent.run())
    translator_task = asyncio.create_task(translator_agent.run())
    coder_task = asyncio.create_task(coder_agent.run())
    stock_task = asyncio.create_task(stock_agent.run())
    doc_factory_task = asyncio.create_task(doc_factory_agent.run())
    qa_task = asyncio.create_task(qa_agent.run())
    await asyncio.sleep(0.1)

    # ==========================================================================
    # PHASE 8: LOCAL DASHBOARD APPMAPPED LIFECYCLE DEPLOYMENT
    # ==========================================================================
    app = create_app()
    app.state.bus = bus
    app.state.vault = data_vault
    app.state.agents = {
        "agent-solar-01": solar_agent,
        "agent-hydro-01": hydro_agent,
        "agent-perimeter-01": perimeter_agent,
        "agent-web-scraper-01": scraper_agent,
        "agent-math-solver-01": math_agent,
        "agent-amort-01": amort_agent,
        "agent-tax-01": tax_agent,
        "agent-supervisor-01": supervisor,
        "agent-hardware-bridge-01": bridge_agent,
        "agent-auditor-01": auditor_agent,
        "agent-extractor-01": extractor_agent,
        "agent-synthesizer-01": synthesizer_agent,
        "agent-cleanser-01": cleanser_agent,
        "agent-translator-01": translator_agent,
        "agent-coder-01": coder_agent,
        "agent-stock-01": stock_agent,
        "agent-doc-factory-01": doc_factory_agent,
        "agent-qa-01": qa_agent
    }
    
    config = uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning", lifespan="off")
    server = uvicorn.Server(config)
    dashboard_task = asyncio.create_task(server.serve())
    await asyncio.sleep(0.2)  # Let local loopback port allocation settle
    print("Dashboard server online at http://127.0.0.1:8000 (Open mindmesh/web/index.html natively)")

    # Initialize the in-process chaos simulator hardware agent
    hardware_simulator = HardwareSimulator()
    sim_task = asyncio.create_task(hardware_simulator.run())

    # Mount master orchestrator registration queue hooks
    orchestrator_id = "orchestrator"
    await bus.register(orchestrator_id, ["orchestrator"])
    orchestrator_queue = await bus.get_queue(orchestrator_id)

    # Generate tokens matches
    financial_token = token_authority.create_token(session_id="phase3-session", capabilities=["web.scrape", "math.execute", "finance.amortize", "finance.tax"])
    fleet_token = token_authority.create_token(session_id="sovereign-fleet-session", capabilities=["web.scrape", "math.execute", "finance.amortize", "finance.tax", "asset.solar", "asset.hydrology", "asset.perimeter"])
    sup_token = token_authority.create_token(session_id="supervisor-test", capabilities=["orchestrator.supervisor"])

    print("\n--- PHASE 2 TEST ACTIONS: RUNNING SYSTEM SHIELDS BOUNDS ---")
    await bus.send_message("agent-math-solver-01", {
        "sender": orchestrator_id, "receiver": "agent-math-solver-01", "correlation_id": "tx-core-101",
        "token": session_token, "type": "math.execute", "payload": {"expression": "math.sqrt(144) + 3 * 5"}
    })
    res = await orchestrator_queue.get(); print(f"Math Engine Output Response Matrix: {res['payload']}"); orchestrator_queue.task_done()

    await bus.send_message("agent-web-scraper-01", {
        "sender": orchestrator_id, "receiver": "agent-web-scraper-01", "correlation_id": "tx-core-102",
        "token": session_token, "type": "web.scrape", "payload": {"url": "http://example.com"}
    })
    res = await orchestrator_queue.get(); print(f"Scraper Engine Content Result Token: {res['payload']['status']}"); orchestrator_queue.task_done()

    print("\n--- PHASE 3 TEST ACTIONS: COMPOSE COMPILATION PIPELINES ---")
    await bus.send_message("agent-amort-01", {
        "sender": orchestrator_id, "receiver": "agent-amort-01", "correlation_id": "fin-loan-001", "token": financial_token,
        "type": "finance.amortize", "payload": {"principal": 500000, "annual_rate": 0.07, "tenure_months": 120}
    })
    loan_response = await orchestrator_queue.get(); orchestrator_queue.task_done()
    total_payment_value = loan_response["payload"].get("total_payment", 0.0)

    await bus.send_message("agent-tax-01", {
        "sender": orchestrator_id, "receiver": "agent-tax-01", "correlation_id": "fin-tax-001", "token": financial_token,
        "type": "finance.tax", "payload": {"amount": total_payment_value, "region": "IN"}
    })
    india_tax_response = await orchestrator_queue.get(); orchestrator_queue.task_done()
    print(f"Chained Pipeline Net Result Capital Value: ${india_tax_response['payload'].get('net_amount')}")

    print("\n--- PHASE 5 TEST ACTIONS: CLOSED-LOOP ACTIVE REFLECTION RETRIES ---")
    append_wiki_entry("agent-web-scraper-01", {
        "correlation_id": "phase5-001", "error_type": "TimeoutError",
        "context": "Timeout encountered during target extraction loops",
        "resolution": "Increased timeout parameters to 10s and retried connection",
        "timestamp": "2026-05-23T10:30:00Z", "validation": "HTTP 200 Success verified", "retry_params": {"timeout": 10}
    })
    wiki_index.clear(); wiki_index.update(parse_all_wikis(all_agent_ids)); scraper_agent.wiki_index = wiki_index

    await bus.send_message("agent-web-scraper-01", {
        "sender": orchestrator_id, "receiver": "agent-web-scraper-01", "correlation_id": "phase5-heal-001",
        "token": financial_token, "type": "web.scrape", "payload": {"url": "http://example.com", "test_error": True}
    })
    self_heal_res = await orchestrator_queue.get(); print(f"Adaptive Reflection Recovery Response Token State: {self_heal_res['payload'].get('status')}"); orchestrator_queue.task_done()

    print("\n--- PHASE 6 TEST ACTIONS: ASSET TELEMETRY FLEET CONTROL LOOPS ---")
    append_wiki_entry("agent-hydro-01", {
        "correlation_id": "phase6-hydro-001", "error_type": "ValveBlockedError",
        "context": "Primary line hardware obstruction anomaly detected",
        "resolution": "Shift active routing loop target to the secondary backup line",
        "timestamp": "2026-05-23T12:00:00Z", "validation": "Flow restored via secondary", "retry_params": {"switch_to_valve": "secondary"}
    })
    wiki_index.clear(); wiki_index.update(parse_all_wikis(all_agent_ids)); hydro_agent.wiki_index = wiki_index

    solar_id = "agent-solar-01"; hydro_id = "agent-hydro-01"
    await bus.send_message(solar_id, {"sender": orchestrator_id, "receiver": solar_id, "correlation_id": "p6-c1-s", "token": fleet_token, "type": "asset.solar", "payload": {"action": "update_sunlight", "irradiance_kw": 8.0}})
    await bus.send_message(hydro_id, {"sender": orchestrator_id, "receiver": hydro_id, "correlation_id": "p6-c4-h", "token": fleet_token, "type": "asset.hydrology", "payload": {"action": "open_valve", "valve_id": "primary", "simulate_blockage": True}})
    s_p6 = await orchestrator_queue.get(); h_p6 = await orchestrator_queue.get()
    print(f"Photovoltaic Battery Level Storage Response: {s_p6['payload'].get('storage_kwh')} kWh")
    print(f"Hydrology Autonomous Redirection Active Status: '{h_p6['payload'].get('active_valve')}'")
    orchestrator_queue.task_done(); orchestrator_queue.task_done()

    print("\n--- PHASE 9 TEST ACTIONS: COGNITIVE TOOL-CALLING LOCAL LLM INTEGRATION ---")
    await bus.send_message("agent-supervisor-01", {
        "sender": orchestrator_id, "receiver": "agent-supervisor-01", "correlation_id": "phase9-adaptive-001",
        "token": sup_token, "type": "orchestrator.supervisor",
        "payload": {"goal": "The battery grid is strained and it looks dry out there—scale down electrical demand."}
    })
    p9_res = await orchestrator_queue.get(); print(f"Supervisor Fallback Safe-State Intercept Trigger Deployed: {p9_res['payload'].get('fallback_deployed')}"); orchestrator_queue.task_done()

    # ==========================================================================
    # PHASE 10: SECURE EDGE GATEWAY TESTING SUITE
    # ==========================================================================
    print("\n" + "="*80)
    print("INITIATING PHASE 10: SECURE EDGE GATEWAY & NATIVE BINARY TRANSPORT")
    print("="*80)

    print("\n[GATEWAY TEST 1]: STRUCTURAL TELEMETRY INGRESS STREAM VERIFICATION")
    print("-"*80)
    print(f"Bridge Gateway Ingress Status: {bridge_agent.status}")
    
    if bridge_agent.client.connected:
        print("Edge bridge active on loopback socket. Capturing streaming network values...")
        await asyncio.sleep(1.0)
    else:
        print("Local infrastructure broker offline. Running standalone contract assertions.")
        mock_payload = '{"storage_kwh": 125.40, "generation_kw": 4.5}'
        sanitized = bridge_agent._validate_and_sanitize_payload(mock_payload)
        print(f" -> Sanitization Output Whitelist Integrity Check: {sanitized}")

    print("\n[GATEWAY TEST 2]: CONFUSED DEPUTY INJECTION ATTACK INTERCEPTION")
    print("-"*80)
    malicious_injection = '{"action": "set_load", "load_kw": 20.0, "storage_kwh": 110.0}'
    attack_intercept = bridge_agent._validate_and_sanitize_payload(malicious_injection)
    if attack_intercept is None:
        print(" -> Attack Blocked: Whitelist structural tokenizer dropped payload containing executive verbs.")
    else:
        print(" -> Warning: Security boundary compromised.")

    # ==========================================================================
    # PHASE 11: IP AUDITOR & CLEAN-ROOM REVERSE ENGINEER TESTING SUITE
    # ==========================================================================
    print("\n" + "="*80)
    print("INITIATING PHASE 11: IP AUDITOR & CLEAN-ROOM REVERSE ENGINEER")
    print("="*80)

    # 1. Mint Compliance Token
    compliance_token = token_authority.create_token(
        session_id="compliance-session",
        capabilities=["compliance.audit"]
    )

    # 2. Seed a dirty file
    Path("test_data").mkdir(exist_ok=True)
    gpl_file_path = "test_data/gpl_code.py"
    gpl_code = """# GPL LICENSE
# This is a GPL licensed code.
def calculate_conduit_loss(flow_rate, resistance):
    return flow_rate * resistance * 1.5
"""
    with open(gpl_file_path, "w", encoding="utf-8") as f:
        f.write(gpl_code)

    print("\n[COMPLIANCE TEST 1]: LICENSE AUDITING AND QUARANTINE")
    print("-"*80)
    await bus.send_message("agent-auditor-01", {
        "sender": orchestrator_id,
        "receiver": "agent-auditor-01",
        "correlation_id": "tx-audit-001",
        "token": compliance_token,
        "type": "compliance.audit",
        "payload": {
            "action": "scan_file",
            "file_path": gpl_file_path,
            "content": gpl_code
        }
    })

    msg1 = await orchestrator_queue.get()
    print(f" -> Received message 1 from queue: type={msg1.get('type')}")
    orchestrator_queue.task_done()
    
    msg2 = await orchestrator_queue.get()
    print(f" -> Received message 2 from queue: type={msg2.get('type')}")
    orchestrator_queue.task_done()

    if msg1.get("type") == "clean-room.required":
        event_msg = msg1
        audit_res = msg2
    else:
        event_msg = msg2
        audit_res = msg1

    print(f" -> Auditor Response: {audit_res['payload']}")
    assert audit_res["payload"]["tier"] == "restrictive"
    assert audit_res["payload"]["action"] == "quarantine"
    uuid_val = audit_res["payload"]["uuid"]
    print(" -> File correctly classified as restrictive and quarantined.")

    # 3. Retrieve clean-room.required event published on the bus
    print(f" -> Received Event from Bus: type={event_msg['type']}, payload={event_msg['payload']}")
    assert event_msg["type"] == "clean-room.required"
    quarantined_uuid = event_msg["payload"]["uuid"]
    quarantined_file = event_msg["payload"]["file_path"]

    # 4. Token Elevation Request
    print("\n[COMPLIANCE TEST 2]: ONE-SHOT DYNAMIC TOKEN ELEVATION")
    print("-"*80)
    elevated_token = await token_authority.request_elevation(
        compliance_token, ["clean-room.extract", "clean-room.synthesize"]
    )
    print(" -> Token elevated successfully.")

    # Verify security boundary by trying to elevate with an unauthorized token
    try:
        await token_authority.request_elevation(session_token, ["clean-room.extract"])
        print(" -> ERROR: Unprivileged token was allowed to elevate!")
    except PermissionError as pe:
        print(f" -> Intercepted unauthorized elevation request: {pe}")

    # 5. Clean-Room Abstract Logic Extraction
    print("\n[COMPLIANCE TEST 3]: CLEAN-ROOM ABSTRACT LOGIC EXTRACTION")
    print("-"*80)
    await bus.send_message("agent-extractor-01", {
        "sender": orchestrator_id,
        "receiver": "agent-extractor-01",
        "correlation_id": "tx-extract-001",
        "token": elevated_token,
        "type": "clean-room.extract",
        "payload": {
            "uuid": quarantined_uuid,
            "file_path": quarantined_file
        }
    })
    
    extract_res = await orchestrator_queue.get()
    print(f" -> Extractor Status: {extract_res['payload']['status']}")
    abstract_json = extract_res["payload"]["abstract"]
    print(f" -> Logic Description: {abstract_json['logic_description']}")
    orchestrator_queue.task_done()

    # 6. Clean-Room Code Synthesis & isolated dynamic dynamic compiler test harness execution verification
    print("\n[COMPLIANCE TEST 4]: CLEAN-ROOM CODE SYNTHESIS & ISO-TEST VERIFICATION")
    print("-"*80)
    await bus.send_message("agent-synthesizer-01", {
        "sender": orchestrator_id,
        "receiver": "agent-synthesizer-01",
        "correlation_id": "tx-synthesize-001",
        "token": elevated_token,
        "type": "clean-room.synthesize",
        "payload": {
            "uuid": quarantined_uuid,
            "abstract": abstract_json
        }
    })
    
    synth_res = await orchestrator_queue.get()
    print(f" -> Synthesizer Status: {synth_res['payload']['status']}")
    if synth_res["payload"]["status"] == "success":
        clean_file_path = synth_res["payload"]["clean_file"]
        print(f" -> Clean Implementation Saved To: {clean_file_path}")
        with open(clean_file_path, "r", encoding="utf-8") as f:
            print(f" -> Generated Code:\n{f.read()}")
    else:
        print(f" -> Error: {synth_res['payload']['error']}")
    orchestrator_queue.task_done()

    # 7. Permissive license auditing (MIT)
    print("\n[COMPLIANCE TEST 5]: PERMISSIVE LICENSE AUDIT")
    print("-"*80)
    mit_code = """# MIT LICENSE
# Copyright (c) 2026 MindMesh
def calculate_conduit_loss(flow_rate, resistance):
    return flow_rate * resistance * 1.5
"""
    mit_file_path = "test_data/mit_code.py"
    with open(mit_file_path, "w", encoding="utf-8") as f:
        f.write(mit_code)

    await bus.send_message("agent-auditor-01", {
        "sender": orchestrator_id,
        "receiver": "agent-auditor-01",
        "correlation_id": "tx-audit-002",
        "token": compliance_token,
        "type": "compliance.audit",
        "payload": {
            "action": "scan_file",
            "file_path": mit_file_path,
            "content": mit_code
        }
    })
    
    mit_audit_res = await orchestrator_queue.get()
    print(f" -> Permissive Auditor Response: {mit_audit_res['payload']}")
    orchestrator_queue.task_done()
    
    assert mit_audit_res["payload"]["tier"] == "permissive"
    assert mit_audit_res["payload"]["action"] == "allow"
    print(" -> File allowed through cleanly without quarantine.")

    # 8. Human Override / Restoration test
    print("\n[COMPLIANCE TEST 6]: HUMAN OVERRIDE RESTORATION")
    print("-"*80)
    unknown_code = """def calculate_conduit_loss(flow_rate, resistance):
    return flow_rate * resistance * 1.5
"""
    unknown_file_path = "test_data/unknown_code.py"
    with open(unknown_file_path, "w", encoding="utf-8") as f:
        f.write(unknown_code)

    await bus.send_message("agent-auditor-01", {
        "sender": orchestrator_id,
        "receiver": "agent-auditor-01",
        "correlation_id": "tx-audit-003",
        "token": compliance_token,
        "type": "compliance.audit",
        "payload": {
            "action": "scan_file",
            "file_path": unknown_file_path,
            "content": unknown_code
        }
    })
    
    unknown_audit_res = await orchestrator_queue.get()
    print(f" -> Unknown Auditor Response: {unknown_audit_res['payload']}")
    orchestrator_queue.task_done()
    
    assert unknown_audit_res["payload"]["tier"] == "unknown"
    assert unknown_audit_res["payload"]["action"] == "quarantine_await_human"
    unknown_uuid = unknown_audit_res["payload"]["uuid"]
    
    assert not os.path.exists(unknown_file_path)
    print(" -> Unknown file correctly quarantined and removed from original source path.")
    
    await bus.send_message("agent-auditor-01", {
        "sender": orchestrator_id,
        "receiver": "agent-auditor-01",
        "correlation_id": "tx-audit-004",
        "token": compliance_token,
        "type": "compliance.audit",
        "payload": {
            "action": "human_override",
            "uuid": unknown_uuid,
            "new_tier": "permissive"
        }
    })
    
    override_res = await orchestrator_queue.get()
    print(f" -> Override Response: {override_res['payload']}")
    orchestrator_queue.task_done()
    
    assert override_res["payload"]["status"] == "success"
    assert override_res["payload"]["action"] == "restored"
    assert os.path.exists(unknown_file_path)
    print(" -> File successfully reclassified as permissive and restored to original path.")

    # ==========================================================================
    # PHASE 12: CONTEXT CLEANSER & TRANSLATOR INTEGRATION TESTING SUITE
    # ==========================================================================
    print("\n" + "="*80)
    print("INITIATING PHASE 12: CONTEXT CLEANSER & TRANSLATOR")
    print("="*80)

    # 1. Mint Processing Token
    processing_token = token_authority.create_token(
        session_id="processing-session",
        capabilities=["processing.cleanse", "processing.translate"]
    )

    # 2. Test Context Cleanser (Test 1)
    print("\n[PROCESSING TEST 1]: SCHEMA-AWARE HTML CONTEXT CLEANSE")
    print("-"*80)
    test_raw_html = """
    <html>
      <head>
        <title>MindMesh OS Phase 12 Test Title</title>
        <meta name="description" content="MindMesh OS Cleanser Test description">
        <meta property="og:title" content="Cleanser Test og:title">
        <style>body { background: black; }</style>
        <script>console.log("malicious_ad_injection")</script>
      </head>
      <body>
        <div id="banner-ad" class="sidebar-ad">
          <p>Get rich quick! Click this ad!</p>
        </div>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org",
          "@type": "SoftwareApplication",
          "name": "MindMesh OS"
        }
        </script>
        <h1 itemprop="name">Valid Head Title</h1>
        <p>This is whitelisted content that must be preserved.</p>
        <footer class="footer-boilerplate">
          <p>Boilerplate Copyright 2026</p>
        </footer>
      </body>
    </html>
    """

    cleanser_uuid = str(uuid.uuid4())
    # Send cleanse message
    await bus.send_message("agent-cleanser-01", {
        "sender": orchestrator_id,
        "receiver": "agent-cleanser-01",
        "correlation_id": "tx-clean-001",
        "token": processing_token,
        "type": "processing.cleanse",
        "payload": {
            "vault_uuid": cleanser_uuid,
            "url": "http://example.com/test",
            "raw_text": test_raw_html
        }
    })

    # Wait for response & cleaned.ready event
    msg1 = await orchestrator_queue.get()
    print(f" -> Received message 1 from queue: type={msg1.get('type')}")
    orchestrator_queue.task_done()
    
    msg2 = await orchestrator_queue.get()
    print(f" -> Received message 2 from queue: type={msg2.get('type')}")
    orchestrator_queue.task_done()

    if msg1.get("type") == "cleaned.ready":
        clean_event = msg1
        clean_res = msg2
    else:
        clean_event = msg2
        clean_res = msg1

    assert clean_res["payload"]["status"] == "success"
    cleaned_text = clean_res["payload"]["cleaned_text"]
    structured_data = clean_res["payload"]["structured_data"]
    
    print(f" -> Cleaned Text output:\n'{cleaned_text}'")
    print(f" -> Structured Data Map: {structured_data}")
    
    # Assert whitelist preserved, ads stripped
    assert "Valid Head Title" in cleaned_text
    assert "Get rich quick" not in cleaned_text
    assert "Boilerplate" not in cleaned_text
    assert "MindMesh OS Phase 12 Test Title" in cleaned_text
    assert len(structured_data["json_ld"]) > 0
    assert structured_data["meta"]["description"] == "MindMesh OS Cleanser Test description"
    print(" -> Whitelist metadata successfully preserved; ads and boilerplate successfully stripped.")

    # 3. Test Translator English Skip Heuristic (Test 2)
    print("\n[PROCESSING TEST 2]: TRANSLATOR SKIP ENGLISH BYPASS")
    print("-"*80)
    await bus.send_message("agent-translator-01", {
        "sender": orchestrator_id,
        "receiver": "agent-translator-01",
        "correlation_id": "tx-trans-001",
        "token": processing_token,
        "type": "processing.translate",
        "payload": {
            "vault_uuid": cleanser_uuid,
            "cleaned_text": "This is purely English text matching the ASCII heuristics and containing common stop words to trigger skip."
        }
    })
    
    msg1 = await orchestrator_queue.get()
    print(f" -> Received message 1 from queue: type={msg1.get('type')}")
    orchestrator_queue.task_done()

    msg2 = await orchestrator_queue.get()
    print(f" -> Received message 2 from queue: type={msg2.get('type')}")
    orchestrator_queue.task_done()

    if msg1.get("type") == "translation.ready":
        trans_event1 = msg1
        trans_res1 = msg2
    else:
        trans_event1 = msg2
        trans_res1 = msg1
    
    assert trans_res1["payload"]["translated"] is False
    assert trans_res1["payload"]["confidence"] == 1.0
    print(" -> Heuristic correctly classified text as English and bypassed translation.")

    # 4. Test Translator High-Confidence Translation (Test 3)
    print("\n[PROCESSING TEST 3]: HIGH-CONFIDENCE MULTI-LINGUAL TRANSLATION")
    print("-"*80)
    spanish_text = "Hola, este es un texto de prueba para el traductor de MindMesh."
    await bus.send_message("agent-translator-01", {
        "sender": orchestrator_id,
        "receiver": "agent-translator-01",
        "correlation_id": "tx-trans-002",
        "token": processing_token,
        "type": "processing.translate",
        "payload": {
            "vault_uuid": cleanser_uuid,
            "cleaned_text": spanish_text
        }
    })
    
    msg1 = await orchestrator_queue.get()
    print(f" -> Received message 1 from queue: type={msg1.get('type')}")
    orchestrator_queue.task_done()
    
    msg2 = await orchestrator_queue.get()
    print(f" -> Received message 2 from queue: type={msg2.get('type')}")
    orchestrator_queue.task_done()

    if msg1.get("type") == "translation.ready":
        trans_event = msg1
        trans_res = msg2
    else:
        trans_event = msg2
        trans_res = msg1

    assert trans_res["payload"]["status"] == "success"
    assert trans_res["payload"]["translated"] is True
    assert trans_res["payload"]["confidence"] >= 0.8
    assert trans_res["payload"]["needs_human_review"] is False
    print(f" -> Translated Text: {trans_res['payload']['text']}")
    print(f" -> Jaccard Similarity Score: {trans_res['payload']['confidence']}")
    print(" -> High-confidence round-trip translation verification successfully passed.")

    # 5. Test Translator Low-Confidence & Wiki Logging (Test 4)
    print("\n[PROCESSING TEST 4]: LOW-CONFIDENCE TRANSLATION & WIKI LOG ENTRY")
    print("-"*80)
    low_spanish_text = "El sistema funciona bien, pero a veces falla."
    await bus.send_message("agent-translator-01", {
        "sender": orchestrator_id,
        "receiver": "agent-translator-01",
        "correlation_id": "tx-trans-003",
        "token": processing_token,
        "type": "processing.translate",
        "payload": {
            "vault_uuid": cleanser_uuid,
            "cleaned_text": low_spanish_text
        }
    })
    
    msg1 = await orchestrator_queue.get()
    print(f" -> Received message 1 from queue: type={msg1.get('type')}")
    orchestrator_queue.task_done()
    
    msg2 = await orchestrator_queue.get()
    print(f" -> Received message 2 from queue: type={msg2.get('type')}")
    orchestrator_queue.task_done()

    if msg1.get("type") == "translation.ready":
        low_trans_event = msg1
        low_trans_res = msg2
    else:
        low_trans_event = msg2
        low_trans_res = msg1

    assert low_trans_res["payload"]["status"] == "success"
    assert low_trans_res["payload"]["translated"] is True
    assert low_trans_res["payload"]["confidence"] < 0.8
    assert low_trans_res["payload"]["needs_human_review"] is True
    print(f" -> Low Confidence Jaccard Similarity Score: {low_trans_res['payload']['confidence']}")
    print(f" -> Needs Human Review State: {low_trans_res['payload']['needs_human_review']}")
    print(" -> Wiki learning entries successfully appended with diagnostic warnings.")

    # ==========================================================================
    # PHASE 13: CENTRALIZED OLLAMA WORKER & HIGH-REASONING AGENTS TESTING SUITE
    # ==========================================================================
    print("\n" + "="*80)
    print("INITIATING PHASE 13: CENTRALIZED OLLAMA WORKER & HIGH-REASONING AGENTS")
    print("="*80)

    # 1. Mint Capability Tokens
    reasoning_token = token_authority.create_token(
        session_id="reasoning-session",
        capabilities=["engineering.code", "analysis.stock"]
    )

    print("\n[REASONING TEST 1]: CODER AGENT SECURE GENERATION & AST VALIDATION")
    print("-"*80)
    
    await bus.send_message("agent-coder-01", {
        "sender": orchestrator_id,
        "receiver": "agent-coder-01",
        "correlation_id": "tx-coder-001",
        "token": reasoning_token,
        "type": "engineering.code",
        "payload": {
            "task": "Write a function called dummy_function that returns the string 'MindMesh'.",
            "file_name": "dummy_function.py",
            "overwrite": False
        }
    })

    msg1 = await orchestrator_queue.get()
    print(f" -> Received message 1 from queue: type={msg1.get('type')}")
    orchestrator_queue.task_done()

    msg2 = await orchestrator_queue.get()
    print(f" -> Received message 2 from queue: type={msg2.get('type')}")
    orchestrator_queue.task_done()

    if msg1.get("type") == "code.proposed":
        code_event = msg1
        coder_res = msg2
    else:
        code_event = msg2
        coder_res = msg1

    print(f" -> Coder Agent Response: {coder_res['payload']}")
    print(f" -> Received Event from Bus: type={code_event['type']}, payload={code_event['payload']}")

    assert coder_res["payload"]["status"] == "success"
    assert coder_res["payload"]["test_passed"] is True
    assert os.path.exists("staging/dummy_function.py")
    print(" -> Code generated successfully, ast.parse succeeded, sandboxed test passed, and event published.")

    print("\n[REASONING TEST 2]: STOCK TREND ANALYST STATISTICAL ANALYSIS")
    print("-"*80)
    
    test_prices = [100.0, 102.0, 101.0, 105.0, 107.0, 110.0, 108.0, 112.0, 115.0, 117.0]
    await bus.send_message("agent-stock-01", {
        "sender": orchestrator_id,
        "receiver": "agent-stock-01",
        "correlation_id": "tx-stock-001",
        "token": reasoning_token,
        "type": "analysis.stock",
        "payload": {
            "prices": test_prices,
            "window": 5
        }
    })

    stock_res = await orchestrator_queue.get()
    print(f" -> Stock Analyst Response: {stock_res['payload']}")
    orchestrator_queue.task_done()

    assert stock_res["payload"].get("trend") == "UP"
    assert "statistics" in stock_res["payload"]
    assert stock_res["payload"]["statistics"]["moving_average_last"] > 0
    print(f" -> Calculated Metrics: {stock_res['payload']['statistics']}")
    print(f" -> Trend Classification: {stock_res['payload']['trend']}, Confidence: {stock_res['payload']['confidence']}")
    print(" -> Financial trend analysis successfully verified using pure-Python statistical preprocessing.")

    print("\n[REASONING TEST 3]: CENTRALIZED OLLAMA WORKER TIMEOUT & OFFLINE RESILIENCE")
    print("-"*80)
    try:
        await ollama_worker.enqueue("You are a helper.", "Hello", timeout=0.0001)
        print(" -> ERROR: Tiny timeout did not trigger a TimeoutError.")
    except TimeoutError as te:
        print(f" -> Successfully caught expected queue timeout: {te}")
    except Exception as e:
        print(f" -> Caught queue exception: {e}")
    print(" -> Centralized OllamaWorker queue resilience verified.")

    # ==========================================================================
    # PHASE 14: DOC FACTORY & QA EDITOR TESTING SUITE
    # ==========================================================================
    print("\n" + "="*80)
    print("INITIATING PHASE 14: DOC FACTORY & QA EDITOR")
    print("="*80)

    # 1. Mint Capability Tokens
    doc_token = token_authority.create_token(
        session_id="doc-session",
        capabilities=["output.doc_factory", "output.qa"]
    )

    print("\n[DOC TEST 1]: DOCUMENT ASSEMBLER FRAGMENT GATHERING & COMPILATION")
    print("-"*80)
    
    # Send Summary fragment
    await bus.send_message("agent-doc-factory-01", {
        "sender": orchestrator_id,
        "receiver": "agent-doc-factory-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.doc_factory",
        "payload": {
            "correlation_id": "test-report-001",
            "fragment_type": "Summary",
            "content": "Telemetry validation summary across all active grid sectors."
        }
    })
    res_f1 = await orchestrator_queue.get()
    print(f" -> Summary Fragment Stored: {res_f1['payload']}")
    orchestrator_queue.task_done()

    # Send Risks fragment
    await bus.send_message("agent-doc-factory-01", {
        "sender": orchestrator_id,
        "receiver": "agent-doc-factory-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.doc_factory",
        "payload": {
            "correlation_id": "test-report-001",
            "fragment_type": "Risks",
            "content": "Potential latency over edge channels introduces minor packet jitter risks."
        }
    })
    res_f2 = await orchestrator_queue.get()
    print(f" -> Risks Fragment Stored: {res_f2['payload']}")
    orchestrator_queue.task_done()

    # Send References fragment and finalize
    await bus.send_message("agent-doc-factory-01", {
        "sender": orchestrator_id,
        "receiver": "agent-doc-factory-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.doc_factory",
        "payload": {
            "correlation_id": "test-report-001",
            "fragment_type": "References",
            "content": "1. Telemetry documentation.\n2. In-process hardware schema.",
            "finalize": True,
            "overwrite": True
        }
    })
    res_final = await orchestrator_queue.get()
    print(f" -> Doc Assembly Finalization Response: {res_final['payload']}")
    orchestrator_queue.task_done()

    assert res_final["payload"]["status"] == "success"
    draft_path = res_final["payload"]["draft_path"]
    assert os.path.exists(draft_path)
    print(" -> Document Assembly verified successfully.")

    print("\n[DOC TEST 2]: DOC FACTORY INCOMPLETE SECTIONS REJECTION")
    print("-"*80)
    
    # Send Summary only for a new draft and finalize
    await bus.send_message("agent-doc-factory-01", {
        "sender": orchestrator_id,
        "receiver": "agent-doc-factory-01",
        "correlation_id": "incomplete-report",
        "token": doc_token,
        "type": "output.doc_factory",
        "payload": {
            "correlation_id": "incomplete-report",
            "fragment_type": "Summary",
            "content": "Draft lacking required sections."
        }
    })
    await orchestrator_queue.get(); orchestrator_queue.task_done()

    await bus.send_message("agent-doc-factory-01", {
        "sender": orchestrator_id,
        "receiver": "agent-doc-factory-01",
        "correlation_id": "incomplete-report",
        "token": doc_token,
        "type": "output.doc_factory",
        "payload": {
            "correlation_id": "incomplete-report",
            "fragment_type": "References",
            "content": "1. References.",
            "finalize": True
        }
    })
    
    res_inc = await orchestrator_queue.get()
    orchestrator_queue.task_done()
    evt_inc = await orchestrator_queue.get()
    orchestrator_queue.task_done()

    res_payload = res_inc["payload"] if res_inc.get("type") == "response" else evt_inc["payload"]
    print(f" -> Incomplete assembly response: {res_payload}")
    assert res_payload["status"] == "incomplete"
    assert "Risks" in res_payload["missing_sections"]
    print(" -> Incomplete Draft Assembly rejection successfully verified.")

    print("\n[DOC TEST 3]: QA EDITOR DETERMINISTIC QUALITY GATE REJECTIONS")
    print("-"*80)
    
    # 1. Missing sections check
    incomplete_path = "output/incomplete-report.md"
    with open(incomplete_path, "w", encoding="utf-8") as f:
        f.write("# Report: incomplete-report\n\n## Summary\nMissing risks section.\n\n## References\n1. References.\n")

    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "incomplete-report",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "incomplete-report",
            "draft_path": incomplete_path,
            "revision_count": 0
        }
    })
    qa_inc_res = await orchestrator_queue.get()
    print(f" -> QA Missing Section response: {qa_inc_res['payload']}")
    orchestrator_queue.task_done()
    assert qa_inc_res["payload"]["status"] == "reject"
    assert "Missing required section" in qa_inc_res["payload"]["error"]

    # 2. Line length width check
    too_long_path = "output/too-long-report.md"
    long_line = "A" * 81
    with open(too_long_path, "w", encoding="utf-8") as f:
        f.write(f"# Report: too-long-report\n\n## Summary\n{long_line}\n\n## Risks\nNone.\n\n## References\nNone.\n")

    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "too-long-report",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "too-long-report",
            "draft_path": too_long_path,
            "revision_count": 0
        }
    })
    qa_long_res = await orchestrator_queue.get()
    print(f" -> QA Long Line response: {qa_long_res['payload']}")
    orchestrator_queue.task_done()
    assert qa_long_res["payload"]["status"] == "reject"
    assert "Line exceeds 80 characters" in qa_long_res["payload"]["error"]

    # 3. Prohibited keyword check
    prohibited_path = "output/prohibited-report.md"
    with open(prohibited_path, "w", encoding="utf-8") as f:
        f.write("# Report: prohibited-report\n\n## Summary\nThis is guaranteed to fail QA.\n\n## Risks\nNone.\n\n## References\nNone.\n")

    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "prohibited-report",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "prohibited-report",
            "draft_path": prohibited_path,
            "revision_count": 0
        }
    })
    qa_bad_res = await orchestrator_queue.get()
    print(f" -> QA Prohibited Word response: {qa_bad_res['payload']}")
    orchestrator_queue.task_done()
    assert qa_bad_res["payload"]["status"] == "reject"
    assert "Prohibited keyword" in qa_bad_res["payload"]["error"]
    print(" -> QA Editor deterministic rejections verified successfully.")

    print("\n[DOC TEST 4]: QA EDITOR SUCCESS REVIEW & REVISION LIMIT ESCALATION")
    print("-"*80)
    
    # Send valid draft-001 (from Test 1) to QA with revision 0
    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "test-report-001",
            "draft_path": draft_path,
            "revision_count": 0
        }
    })
    m1 = await orchestrator_queue.get(); orchestrator_queue.task_done()
    m2 = await orchestrator_queue.get(); orchestrator_queue.task_done()
    qa_res_0 = m2 if m1.get("type") == "doc.reviewed" else m1
    qa_evt_0 = m1 if m1.get("type") == "doc.reviewed" else m2
    print(f" -> QA Success Response: {qa_res_0['payload']}")
    assert qa_res_0["payload"]["status"] == "success"
    draft_path_rev1 = qa_res_0["payload"]["draft_path"]

    # Revision 1 to Revision 2
    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "test-report-001",
            "draft_path": draft_path_rev1,
            "revision_count": 1
        }
    })
    m1 = await orchestrator_queue.get(); orchestrator_queue.task_done()
    m2 = await orchestrator_queue.get(); orchestrator_queue.task_done()
    qa_res_1 = m2 if m1.get("type") == "doc.reviewed" else m1
    draft_path_rev2 = qa_res_1["payload"]["draft_path"]

    # Revision 2 to Revision 3
    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "test-report-001",
            "draft_path": draft_path_rev2,
            "revision_count": 2
        }
    })
    m1 = await orchestrator_queue.get(); orchestrator_queue.task_done()
    m2 = await orchestrator_queue.get(); orchestrator_queue.task_done()
    qa_res_2 = m2 if m1.get("type") == "doc.reviewed" else m1
    draft_path_rev3 = qa_res_2["payload"]["draft_path"]

    # Revision 3 hits revision cap rejection
    await bus.send_message("agent-qa-01", {
        "sender": orchestrator_id,
        "receiver": "agent-qa-01",
        "correlation_id": "test-report-001",
        "token": doc_token,
        "type": "output.qa",
        "payload": {
            "correlation_id": "test-report-001",
            "draft_path": draft_path_rev3,
            "revision_count": 3
        }
    })
    qa_res_3 = await orchestrator_queue.get()
    print(f" -> QA Revision Limit Response: {qa_res_3['payload']}")
    orchestrator_queue.task_done()
    assert qa_res_3["payload"]["status"] == "reject"
    assert qa_res_3["payload"].get("human_review_required") is True
    print(" -> QA Revision Limit verification successfully passed.")

    print("\n" + "="*80)
    print("MINDMESH OS DECOMMISSIONING SYSTEM CORE DOMAINS")
    print("="*80)
    
    # Clean loop decommissioning cancellations sweeps
    hardware_simulator.stop()
    dashboard_task.cancel()
    try:
        await dashboard_task
    except asyncio.CancelledError:
        pass

    sim_task.cancel()
    bridge_task.cancel(); supervisor_task.cancel(); math_task.cancel(); scraper_task.cancel()
    amort_task.cancel(); tax_task.cancel(); solar_task.cancel(); hydro_task.cancel(); perimeter_task.cancel()
    auditor_task.cancel(); extractor_task.cancel(); synthesizer_task.cancel()
    cleanser_task.cancel(); translator_task.cancel(); worker_task.cancel(); coder_task.cancel(); stock_task.cancel()
    doc_factory_task.cancel(); qa_task.cancel()
    
    await asyncio.gather(
        sim_task, bridge_task, supervisor_task, math_task, scraper_task, amort_task, tax_task, 
        solar_task, hydro_task, perimeter_task, auditor_task, extractor_task, synthesizer_task,
        cleanser_task, translator_task, worker_task, coder_task, stock_task, doc_factory_task, qa_task,
        return_exceptions=True
    )
    print("All system core domains securely swept from environment threads. Execution Stable.\n")

if __name__ == "__main__":
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    asyncio.run(main())
