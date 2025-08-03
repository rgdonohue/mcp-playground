# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MCP Playground is a CLI and web interface for building, testing, and deploying modular agentic workflows (MCPs) for geospatial analysis. This is currently in the planning/design phase with comprehensive PRD and SDD documentation.

## Architecture (from SDD)

The system consists of four primary components:

1. **CLI Tool** (`mcp-playground`) - User interaction and orchestration using Python + Typer
2. **Workflow Engine** - Configuration management, prompt generation, and execution
3. **Prompt Debugger** - Web app (FastAPI + React) for previewing and tuning prompts
4. **Execution Runtime** - Safe execution of workflows with structured logging

## Planned File Structure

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

## Key Configuration Files

### `config.yaml` Format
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

### `prompt.yaml` Format
```yaml
system_prompt: |
  You are a watershed delineation expert. Given elevation data and a pour point,
  generate a TauDEM processing chain using GDAL and QGIS-compatible outputs.
context_injection:
  - dem_summary: "{{ dem_metadata }}"
  - user_goal: "{{ config.inputs.goal }}"
```

## Planned CLI Commands

```bash
# Initialize new workflow
mcp-playground init watershed-analysis

# Test with sample data (dry run)
mcp-playground test

# Execute full workflow
mcp-playground run

# View execution logs
mcp-playground logs --workflow watershed-analysis
```

## Technology Stack

- **Python 3.9+** for CLI and workflow engine
- **Typer** for CLI framework
- **FastAPI** for web interface backend
- **React** for frontend debugger
- **GDAL/OGR** for geospatial processing
- **Docker** for sandboxed execution

## Development Status

This repository currently contains:
- PRD.md - Comprehensive product requirements document (revised with extended timeline)
- SDD.md - Software design document with technical architecture (revised with security focus)
- .claude/settings.local.json - Claude permissions configuration
- README.md - Project overview and getting started guide

No implementation code exists yet - this is in the planning phase with validation-first approach.

## Security Considerations (Enhanced)

- **Container-based sandboxing:** All AI-generated commands execute in isolated Docker containers
- **Allowlist command validation:** Only pre-approved command patterns are executable
- **Human approval gates:** All destructive operations require explicit user confirmation
- **Comprehensive audit logging:** Complete command history with timestamps and results
- **AI model safety:** Multiple fallback mechanisms and model switching support
- **Resource limitations:** CPU, memory, and disk usage constraints in execution environment