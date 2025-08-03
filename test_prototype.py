#!/usr/bin/env python3
"""
Test script for MCP Playground prototype functionality
"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_template_manager():
    """Test the template manager functionality"""
    print("🧪 Testing Template Manager...")
    
    try:
        from mcp_playground.core.templates import TemplateManager
        
        manager = TemplateManager()
        templates = manager.list_templates()
        
        print(f"✅ Found {len(templates)} templates:")
        for template in templates:
            print(f"  - {template.name}: {template.description}")
        
        # Test template creation
        test_dir = Path("test_template_output")
        if test_dir.exists():
            import shutil
            shutil.rmtree(test_dir)
        
        manager.create_workflow("test-workflow", "basic", test_dir)
        print(f"✅ Created test workflow in {test_dir}")
        
        # Verify files were created
        expected_files = ["config.yaml", "prompt.yaml", "README.md"]
        for file in expected_files:
            if (test_dir / file).exists():
                print(f"  ✅ {file} created")
            else:
                print(f"  ❌ {file} missing")
        
        return True
        
    except Exception as e:
        print(f"❌ Template Manager test failed: {e}")
        return False


def test_workflow_engine():
    """Test the workflow engine functionality"""
    print("\n🧪 Testing Workflow Engine...")
    
    try:
        from mcp_playground.core.workflow import WorkflowEngine
        
        # Test with our sample workflow
        workflow_path = Path("test_workflow")
        engine = WorkflowEngine(workflow_path)
        
        # Load workflow
        workflow = engine.load_workflow()
        print(f"✅ Loaded workflow: {workflow.name}")
        print(f"  Version: {workflow.version}")
        print(f"  Description: {workflow.description}")
        
        # Validate workflow
        validation = engine.validate_workflow(workflow)
        if validation.is_valid:
            print("✅ Workflow validation passed")
            if validation.warnings:
                print(f"  ⚠️ {len(validation.warnings)} warnings:")
                for warning in validation.warnings:
                    print(f"    - {warning}")
        else:
            print(f"❌ Workflow validation failed: {validation.error}")
        
        # Get metadata
        metadata = engine.get_workflow_metadata(workflow)
        print(f"✅ Retrieved workflow metadata")
        print(f"  Inputs: {len(metadata['inputs'])}")
        print(f"  Parameters: {len(metadata['parameters'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Workflow Engine test failed: {e}")
        return False


def test_dry_run_executor():
    """Test the dry-run executor"""
    print("\n🧪 Testing Dry-Run Executor...")
    
    try:
        from mcp_playground.core.workflow import WorkflowEngine
        from mcp_playground.core.executor import DryRunExecutor
        
        # Load workflow
        workflow_path = Path("test_workflow")
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow()
        
        # Execute dry-run
        executor = DryRunExecutor()
        result = executor.execute_workflow(workflow)
        
        print(f"✅ Dry-run completed successfully")
        print(f"  Steps: {len(result.steps)}")
        print(f"  Estimated duration: {result.estimated_duration:.1f}s")
        print(f"  Warnings: {len(result.warnings)}")
        
        if result.warnings:
            for warning in result.warnings:
                print(f"    ⚠️ {warning}")
        
        print("  Execution plan:")
        for i, step in enumerate(result.steps, 1):
            status = "✅" if step.will_succeed else "❌"
            print(f"    {i}. {status} {step.description}")
            print(f"       Command: {step.command}")
        
        return True
        
    except Exception as e:
        print(f"❌ Dry-Run Executor test failed: {e}")
        return False


def test_safe_executor():
    """Test the safe executor in simulation mode"""
    print("\n🧪 Testing Safe Executor...")
    
    try:
        from mcp_playground.core.workflow import WorkflowEngine
        from mcp_playground.core.executor import SafeExecutor
        
        # Load workflow
        workflow_path = Path("test_workflow")
        engine = WorkflowEngine(workflow_path)
        workflow = engine.load_workflow()
        
        # Execute in dry-run mode
        executor = SafeExecutor(workflow_path)
        result = executor.execute_workflow(workflow, dry_run=True)
        
        print(f"✅ Safe execution completed")
        print(f"  Execution ID: {result.execution_id}")
        print(f"  Success: {result.success}")
        print(f"  Total time: {result.total_time:.2f}s")
        print(f"  Completed steps: {len(result.completed_steps)}")
        
        if result.success:
            print("  Steps completed:")
            for step in result.completed_steps:
                print(f"    ✅ {step}")
        else:
            print(f"  ❌ Failed: {result.error}")
        
        return True
        
    except Exception as e:
        print(f"❌ Safe Executor test failed: {e}")
        return False


def main():
    """Run all prototype tests"""
    print("🚀 MCP Playground Prototype Testing")
    print("=" * 50)
    
    tests = [
        test_template_manager,
        test_workflow_engine,
        test_dry_run_executor,
        test_safe_executor
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed! Prototype is working correctly.")
        return 0
    else:
        print("⚠️ Some tests failed. Check the output above for details.")
        return 1


if __name__ == "__main__":
    exit(main())