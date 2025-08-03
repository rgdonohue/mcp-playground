# test-workflow

Basic geospatial analysis workflow

## Overview

This workflow was created from the `basic` template.

## Files

- `config.yaml` - Workflow configuration and parameters
- `prompt.yaml` - AI prompt template for workflow generation
- `data/` - Input data directory
- `outputs/` - Generated outputs directory
- `logs/` - Execution logs

## Usage

1. **Configure the workflow:**
   ```bash
   # Edit config.yaml with your specific parameters
   vim config.yaml
   ```

2. **Test the workflow:**
   ```bash
   mcp-playground test
   ```

3. **Run the workflow:**
   ```bash
   mcp-playground run
   ```

4. **View results:**
   ```bash
   ls outputs/
   mcp-playground logs list
   ```

## Customization

### Input Data
Place your input files in the `data/` directory and update the `inputs` section in `config.yaml`.

### Parameters
Modify the `parameters` section in `config.yaml` to adjust processing options.

### AI Instructions
Edit `prompt.yaml` to customize how the AI generates your workflow steps.

## Troubleshooting

- Check logs: `mcp-playground logs show <execution-id>`
- Validate config: `mcp-playground test config`
- System status: `mcp-playground status system`

For more information, see the [MCP Playground documentation](README.md).
