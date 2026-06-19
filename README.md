# MindMesh OS

MindMesh OS is a secure, decentralized multi-agent operating system and cognitive runtime. It is designed to orchestrate asynchronous, cooperative cognitive agent fleets with hard security boundaries, real-time telemetry pipelines, self-healing reflection loops, and local LLM integration.

---

## 🚀 System Architecture

MindMesh OS is structured in logical layers to ensure absolute security, reliability, and low-latency execution:

```
                  ┌──────────────────────────────────────────┐
                  │        Secure Management Dashboard       │
                  │              (FastAPI + Web)             │
                  └────────────────────┬─────────────────────┘
                                       │
                  ┌────────────────────▼─────────────────────┐
                  │         Sovereign Supervisor Plane       │
                  │             (Supervisor Agent)           │
                  └────────────────────┬─────────────────────┘
                                       │
                  ┌────────────────────▼─────────────────────┐
                  │         Cognitive Agent Fleet            │
                  │   (Math, Scraper, IP Audit, QA, etc.)    │
                  └────────────────────┬─────────────────────┘
                                       │
 ┌───────────────────────┬─────────────┼─────────────┬────────────────────────┐
 │                       │             │             │                        │
┌▼──────────────────────┐┌▼────────────▼────────────┐┌▼──────────────────────┐┌▼─────────────────────┐
│    Message Bus        ││   Cryptographic Vault    ││   Circuit Breaker     ││  Self-Healing Wiki   │
│   (mesh.py Queue)     ││ (TokenAuthority/Vault)   ││    State Machine      ││  (wiki_helper.py)    │
└───────────────────────┘└──────────────────────────┘└───────────────────────┘└──────────────────────┘
```

### 1. Core Infrastructure & Security
* **Message Bus (`mesh.py`):** An asynchronous, decoupled event-driven routing backplane coordinating agent communications natively. Equipped with thread-safe ephemeral registration/unregistration.
* **Token Authority (`security.py`):** Issues and validates capability-based asymmetric RS256 JSON Web Tokens (JWT) to enforce fine-grained access control on agent communication channels.
* **Data Vault (`encryption.py`):** Secure AES-256-GCM symmetric encryption vault wrapping agent-level data persistence and credential storage.
* **Circuit Breakers (`circuit_breaker.py`):** Integrates per-node failure isolation machines (CLOSED/OPEN/HALF-OPEN states) preventing cascading failures across the bus.
* **Self-Healing Engine (`wiki_helper.py` & `base.py`):** Cross-agent learning engine that appends runtime faults to a shared Wiki, permitting automatic parameter reflection and adjustment (e.g. dynamic timeouts or target adjustments).

### 2. Cognitive Agent Fleet
* **Supervisor Agent (`supervisor.py`):** Decomposes complex human instructions, creates execution plans, requests tokens, and aggregates results.
* **Web Scraper Agent (`web_scraper.py`):** Features SSRF private IP lookup block guards, data vault encryption, and instant bus queueing.
* **Math Solver Agent (`math_solver.py`):** Spawns isolated evaluation subprocesses (configured with `CREATE_NEW_PROCESS_GROUP` on Windows).
* **Financial Fleet (`amortization.py`, `tax.py`):** Performs progressive tax brackets and amortization plans with high-precision Decimal calculation.
* **Asset Telemetry Agents (`solar_manager.py`, `hydrology_monitor.py`, `perimeter_security.py`):** Performs load-shedding, valve flow adjustments, and perimeter breach monitoring.
* **IP Auditor & Clean-Room RE (`ip_auditor.py`, `clean_room.py`):** Classifies copyleft licenses (GPL, etc.), quarantines dirty code, extracts abstract specs via LLM, and synthesizes clean MIT-compliant implementations.
* **Data Sanitizers (`context_cleanser.py`, `translator.py`):** Clean HTML boilerplate and run back-translation loops to verify translation Jaccard similarity confidence thresholds.
* **Engineering Agents (`coder_agent.py`, `stock_analyst.py`):** Safe sandboxed code writing with AST verification and statistical price preprocessors (moving average, volatility, RSI).
* **Quality Assembly Pipeline (`doc_factory.py`, `qa_editor.py`):** Sequentially aggregates report fragments, validates deterministic constraints (missing headers, 80-character line width, prohibited keywords), and performs LLM-driven style refinement (max 3 revisions).

### 3. Industrial Telemetry Gateway
* **MQTT Engine (`mqtt_client.py`):** Low-level native async implementation of MQTT 3.1.1 streams handling framing, packets, and QoS 1 loops.
* **Hardware Bridge (`hardware_bridge.py`):** Rates-limits ingress telemetry up to 50 messages/sec and validates data schemas against executive injections.
* **Hardware Simulator (`hardware_sim.py`):** Publishes battery storage drift and fluid flow noise.

---

## 🛠️ Installation & Setup

### Prerequisites
* Python 3.11 or later
* Git
* (Optional) [Ollama](https://ollama.com/) running locally with your model (e.g., `llama3.2:3b` or `qwen2.5-coder:3b`)

### Get Started
1. **Clone the Repository:**
   ```bash
   git clone https://github.com/murali19980/mindmesh.git
   cd mindmesh
   ```

2. **Initialize Environment Variables:**
   If using a custom model on local Ollama:
   ```powershell
   # Windows PowerShell
   $env:OLLAMA_MODEL="llama3.2:3b"
   ```
   ```bash
   # Linux/macOS
   export OLLAMA_MODEL="llama3.2:3b"
   ```

---

## 🚦 Running Verification Suite

MindMesh OS features an integrated kernel orchestration and verification suite in the root directory that tests all components end-to-end:

```bash
python -m mindmesh.main
```

This script will:
* Generate RSA public/private key pairs and mount the DataVault.
* Spawns all agents as background loops.
* Deploys the FastAPI server and starts the management dashboard.
* Initiates test actions validating security filters, math solving, self-healing reflection loops, license quarantine, translation confidence scoring, code generation tests, and report compilation quality gates.
* Decommissions all loops safely upon completion.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
