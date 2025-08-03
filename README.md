# MCP Playground
> The Operating System for Agentic Geospatial Workflows

![MCP Playground](images/mcp-playground.png)

**Status:** Planning & Design Phase  
**Target Release:** Q2 2025 (Extended for validation)  
**Latest Version:** 0.1 - Watershed Edition

---

## Overview

MCP Playground transforms abstract spatial AI workflows into concrete, testable, and collaborative experiences. We're building foundational infrastructure that makes human-AI collaboration in geospatial analysis **transparent**, **reproducible**, and **safe**.

### The Problem We're Solving

- **80% of time spent on tool integration** instead of solving actual problems
- **AI-powered workflows are black boxes** with no visibility into reasoning
- **No standardized way to test and iterate** on agentic workflows before production
- **Fear of AI making expensive mistakes** in real-world geospatial contexts

### Our Solution

A CLI + web interface for building, testing, and deploying modular agent workflows (MCPs) with:

- **Debug-First Design:** See the prompt, context, and reasoning before execution
- **Fail-Safe Operations:** Built-in fallbacks and human-in-the-loop controls  
- **Workflows as Code:** Everything is version-controlled YAML
- **Container-Based Safety:** AI commands execute in isolated, secure environments

---

## Quick Start

> **Note:** This project is currently in the design phase. No implementation exists yet.

### Planned Usage

```bash
# Initialize a new workflow
mcp-playground init my-analysis

# Test with sample data (safe dry-run)
mcp-playground test

# Debug prompts in web interface
mcp-playground debug

# Execute with real data
mcp-playground run

# View execution logs
mcp-playground logs
```

### Example Workflow Configuration

**`config.yaml`**
```yaml
workflow: watershed-analysis
version: "1.0"
inputs:
  dem_path: "./data/elevation.tif"
  pour_point: [-108.5, 39.2]
parameters:
  min_area_sqkm: 1.0
  snap_distance: 30
```

**`prompt.yaml`**
```yaml
system_prompt: |
  You are a watershed delineation expert. Given elevation data and a pour point,
  create a processing chain using GDAL and TauDEM tools.
context_injection:
  - dem_summary: "{{ dem_metadata }}"
  - user_goal: "{{ workflow.description }}"
```

---

## Architecture

### Core Components

1. **CLI Tool** (`mcp-playground`) - User interaction and orchestration
2. **Workflow Engine** - Configuration management and prompt generation  
3. **Prompt Debugger** - Web interface for preview and tuning
4. **Execution Runtime** - Safe, sandboxed command execution

### Technology Stack

- **Python 3.9+** with Typer for CLI
- **FastAPI + React** for web debugger
- **Docker** for secure sandboxing
- **GDAL/OGR** for geospatial processing

---

## Development Timeline

| Phase | Focus | Duration | Success Criteria |
|-------|-------|----------|------------------|
| **Phase 0** | Validation & Prototyping | Weeks 1-4 | ✅ COMPLETED - All targets exceeded |
| **Phase 1** | Core CLI + Sandboxing | Weeks 5-10 | 🚀 IN PROGRESS - Basic workflows working safely |
| **Phase 2** | Prompt Debugger + Testing | Weeks 11-16 | User testing completed |
| **Phase 3** | Production Hardening | Weeks 17-22 | Security & performance validation |
| **Phase 4** | Market Validation | Weeks 23-24 | >70% beta user retention |

---

## Safety & Security

### Built-in Safeguards

- **Container Isolation:** All AI commands run in Docker containers
- **Command Allowlisting:** Only pre-approved operations are executable
- **Human Approval Gates:** Destructive operations require confirmation
- **Resource Limits:** CPU, memory, and disk usage constraints
- **Complete Audit Trail:** Every action logged with timestamps

### Risk Mitigation

- **Multiple AI Models:** Fallback options prevent single-point-of-failure
- **Comprehensive Testing:** Security, performance, and reliability validation
- **User Validation:** Early feedback loops with target personas
- **Conservative Timelines:** 24-week plan with explicit validation phases

---

## Documentation

- **[PRD.md](PRD.md)** - Complete product requirements and market analysis
- **[SDD.md](SDD.md)** - Technical architecture and implementation details  
- **[CLAUDE.md](CLAUDE.md)** - Development guidance for AI assistants

---

## Target Users

### Primary: Spatial Data Engineers
- Build and maintain geospatial processing pipelines
- Need reproducible, scalable workflows
- Value transparency and debugging capabilities

### Secondary: GIS Analysts  
- Perform routine spatial analyses
- Want AI assistance without losing control
- Need workflows that "just work" reliably

### Tertiary: Research Teams
- Collaborate on spatial AI experiments
- Require reproducible methodologies  
- Share workflows across projects

---

## Contributing

This project is currently in the design and validation phase. We welcome:

- **Feedback on the approach** - Does this solve real problems you face?
- **Technical input** - Architecture suggestions and security considerations
- **User validation** - Are you a target user willing to provide early feedback?

### Get Involved

1. **Review the documentation** - PRD and SDD contain detailed plans
2. **Join the discussion** - Open issues with feedback and suggestions
3. **Beta testing** - Sign up for early access when implementation begins

---

## Roadmap

### Immediate Next Steps
1. **Validate AI reliability** for basic geospatial tasks
2. **Interview target users** to confirm problem assumptions  
3. **Prototype sandboxing** to prove technical feasibility
4. **Build minimal CLI** for basic workflow management

### Future Vision
- Visual workflow builder for non-technical users
- Integration with major cloud geospatial platforms  
- Multi-agent workflows with coordination protocols
- Marketplace for commercial workflow templates

---

## License

This project will be open source. License to be determined during implementation phase.

---

## Contact

**Project Lead:** Richard Donohue, PhD  
**Team:** Spatial AI Infrastructure

For questions, feedback, or collaboration opportunities, please open an issue in this repository.

---

*Clarity is not achieved through automation alone. Clarity arises when intention, instruction, and interaction converge.*