# Software Design Document (SDD)

**Project:** MCP Playground
**Version:** 0.1 (Watershed Edition)
**Date:** August 2025 (Revised)
**Author:** Richard Donohue, PhD

---

## 1. Introduction

### 1.1 Purpose

This document outlines the software design for MCP Playground, a developer-first toolset for building, testing, and executing modular agentic workflows (MCPs) in geospatial analysis. The primary goal is to make AI-powered spatial workflows transparent, reproducible, and safe to use in real-world contexts.

### 1.2 Scope

Version 0.1 will initially support multiple simple geospatial workflows (starting with basic operations before watershed delineation). This includes a CLI interface for initializing, testing, and running workflows, robust sandboxing, and a lightweight web-based prompt debugger. The design prioritizes AI reliability validation and safe execution over feature completeness.

### 1.3 Definitions, Acronyms, and Abbreviations

* **MCP**: Modular Contextual Prompt (a composable agent workflow)
* **CLI**: Command Line Interface
* **DEM**: Digital Elevation Model
* **LLM**: Large Language Model

---

## 2. System Overview

MCP Playground is comprised of four primary components:

1. **CLI Tool** (`mcp-playground`) for user interaction and orchestration
2. **Workflow Engine** for managing configuration, prompt generation, and execution
3. **Prompt Debugger** (web app) for previewing and tuning prompt behavior
4. **Execution Runtime** for running real and dry-run workflows with structured logging

---

## 3. System Architecture

### 3.1 High-Level Diagram

```
+--------------------------+
|      CLI Interface       |
|      (Typer, Python)     |
+-----------+--------------+
            |
            v
+-----------+--------------+
|        Workflow Engine   |
| - YAML Parsing           |
| - Prompt Rendering       |
| - AI Communication       |
+-----------+--------------+
            |
    +-------+-------+
    |               |
    v               v
Prompt Debugger   Execution Runtime
 (FastAPI + React) (Python subprocesses, fallback handling)
```

### 3.2 File Structure

```
mcp_playground/
├── cli/                   # CLI interface (Typer app)
├── core/                  # Workflow engine logic
├── runtime/               # Execution backend
├── debugger/              # Web app backend (FastAPI)
├── frontend/              # Web debugger (React)
├── examples/              # Example workflows
│   └── watershed-analysis/
│       ├── config.yaml
│       ├── prompt.yaml
│       ├── workflow.py
│       ├── test_data/
│       └── logs/
└── tests/                 # Unit tests and fixtures
```

---

## 4. Components

### 4.1 CLI Tool

**Language:** Python
**Framework:** Typer
**Responsibilities:**

* Initialize new workflows with template files
* Run test (dry-run) executions
* Execute workflows with real data
* View logs and audit trails

### 4.2 Workflow Engine

**Responsibilities:**

* Parse and validate `config.yaml` and `prompt.yaml`
* Inject context variables (e.g., DEM metadata)
* Render complete prompt for AI agent
* Track inputs/outputs and manage fallback logic

### 4.3 Prompt Debugger

**Tech Stack:** FastAPI (backend), React (frontend)
**Responsibilities:**

* Display final prompt with injected context
* Simulate AI response (dry-run only)
* Allow parameter editing and re-rendering

### 4.4 Execution Runtime

**Responsibilities:**

* Safely execute agent-generated commands
* Validate outputs and generate logs
* Handle errors and trigger fallbacks

---

## 5. Data Models

### 5.1 `config.yaml`

```yaml
workflow: watershed-analysis
version: 1.0
inputs:
  dem_path: ./data/sample_dem.tif
  pour_point: [-108.5, 39.2]
parameters:
  min_area_sqkm: 1.0
  snap_distance: 30
```

### 5.2 `prompt.yaml`

```yaml
system_prompt: |
  You are a watershed delineation expert. Given elevation data and a pour point,
  generate a TauDEM processing chain using GDAL and QGIS-compatible outputs.
context_injection:
  - dem_summary: "{{ dem_metadata }}"
  - user_goal: "{{ config.inputs.goal }}"
```

### 5.3 Execution Log Format

```json
{
  "workflow_id": "watershed-001",
  "timestamp": "2025-01-15T10:30:00Z",
  "prompt_hash": "abc123...",
  "agent_response": "Processing DEM with gdal_warp...",
  "execution_steps": ["gdal_warp...", "mpiexec -n 4..."],
  "status": "success"
}
```

---

## 6. Security & Safety Considerations (Enhanced)

### 6.1 Sandboxing Strategy
* **Container-based isolation:** All AI-generated commands execute in Docker containers
* **Resource limits:** CPU, memory, and disk usage constraints
* **Network isolation:** Limited or no network access during execution
* **File system restrictions:** Read-only access to input data, write access only to designated output directories

### 6.2 Command Validation
* **Allowlist approach:** Only pre-approved command patterns are executable
* **Parameter validation:** All command arguments validated against expected types and ranges
* **Human approval gates:** Destructive operations require explicit user confirmation
* **Audit logging:** Complete command history with timestamps and results

### 6.3 AI Model Safety
* **Output parsing:** Structured validation of AI responses before execution
* **Fallback mechanisms:** Predefined safe alternatives for common failure modes
* **Rate limiting:** Prevent excessive AI API calls
* **Model switching:** Support for multiple AI providers to reduce single-point-of-failure

---

## 7. Testing Strategy (Comprehensive)

### 7.1 Validation Phase Testing
* **AI Reliability Tests:** Automated test suite against 50+ geospatial task variations
* **Sandboxing Security Tests:** Penetration testing of container isolation
* **User Acceptance Testing:** Structured interviews with 10+ target users

### 7.2 Implementation Testing
* **Unit Tests:** YAML parsing, prompt rendering, logging, command validation
* **Integration Tests:** End-to-end workflows with real data and mock AI responses
* **Security Tests:** Malicious command injection attempts, privilege escalation tests
* **Performance Tests:** Resource usage under various workload conditions
* **Dry-run Verification:** Expected output validation against fixture data
* **Manual Testing:** CLI usability and Debugger UI functionality

### 7.3 Continuous Validation
* **AI Model Regression Testing:** Monitor AI performance over time
* **User Feedback Integration:** Structured collection and analysis of user issues
* **Production Monitoring:** Real-time alerting for failures and performance issues

---

## 8. Milestones (Revised)

| Phase   | Feature                    | Target Completion | Success Criteria |
| ------- | -------------------------- | ----------------- | ---------------- |
| Phase 0 | Validation & Prototyping   | Week 4            | >80% AI success rate, user problem validation |
| Phase 1 | Core CLI + Sandboxing      | Week 10           | Basic workflows working safely |
| Phase 2 | Prompt Debugger + Testing  | Week 16           | User testing completed successfully |
| Phase 3 | Production Hardening       | Week 22           | Security and performance validation |
| Phase 4 | Market Validation          | Week 24           | Beta user retention >70% |

---

## 9. Appendix

### 9.1 Technical References
* GDAL/OGR command reference and safety considerations
* Docker security best practices for untrusted code execution
* LLM prompt engineering guidelines for geospatial tasks
* Example metadata structures for various geospatial data types

### 9.2 Risk Mitigation Details
* AI model fallback decision trees
* Container escape prevention techniques
* Command injection prevention strategies
* Performance degradation handling procedures

### 9.3 Validation Protocols
* AI reliability testing methodology
* User interview scripts and analysis frameworks
* Security testing procedures and acceptance criteria

---

*This is not just software. This is an invitation to reclaim control of AI in spatial workflows — with clarity, care, and collaboration.*
