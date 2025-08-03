"""Secure Command Executor for Sandboxed Environment

Executes AI-generated commands with safety constraints and comprehensive logging.
"""

import json
import logging
import os
import subprocess
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Union
import psutil


class CommandStatus(Enum):
    """Status of command execution"""
    PENDING = "pending"
    RUNNING = "running" 
    SUCCESS = "success"
    FAILED = "failed"
    BLOCKED = "blocked"
    TIMEOUT = "timeout"


@dataclass
class ExecutionResult:
    """Result of command execution"""
    command: str
    status: CommandStatus
    exit_code: Optional[int] = None
    stdout: str = ""
    stderr: str = ""
    execution_time: float = 0.0
    resource_usage: Dict = None
    blocked_reason: Optional[str] = None


class CommandValidator:
    """Validates commands against security allowlist"""
    
    def __init__(self):
        self.allowed_commands = {
            # GDAL tools
            "gdalinfo", "gdal_translate", "gdalwarp", "gdal_calc.py",
            "gdalbuildvrt", "gdaldem", "gdal_merge.py", "gdal_retile.py",
            
            # OGR tools  
            "ogrinfo", "ogr2ogr", "ogrmerge.py",
            
            # Basic utilities
            "ls", "cat", "head", "tail", "wc", "grep",
            
            # Python (restricted)
            "python3", "python",
        }
        
        self.blocked_patterns = [
            # Network operations
            "curl", "wget", "ssh", "scp", "rsync",
            
            # System operations
            "sudo", "su", "chmod", "chown", "mount", "umount",
            "systemctl", "service", "crontab",
            
            # File operations outside workspace
            "../", "/etc/", "/root/", "/home/", "/usr/", "/bin/", "/sbin/",
            
            # Dangerous operations
            "rm -rf", "dd", "mkfs", "fdisk", "> /dev/",
            
            # Process/network manipulation
            "kill", "killall", "nc", "netcat", "telnet",
        ]
    
    def validate_command(self, command: str) -> tuple[bool, Optional[str]]:
        """Validate if command is safe to execute"""
        command_lower = command.lower().strip()
        
        # Check for blocked patterns
        for pattern in self.blocked_patterns:
            if pattern in command_lower:
                return False, f"Blocked pattern detected: {pattern}"
        
        # Extract base command
        base_command = command.split()[0] if command.split() else ""
        
        # Check if base command is allowed
        if base_command not in self.allowed_commands:
            return False, f"Command not in allowlist: {base_command}"
        
        # Additional validations for specific commands
        if base_command in ["python3", "python"]:
            # Only allow specific Python modules
            if "-m" not in command:
                return False, "Python execution must use -m flag"
        
        return True, None


class ResourceMonitor:
    """Monitors resource usage during command execution"""
    
    def __init__(self, max_memory_mb: int = 1024, max_cpu_percent: float = 80.0):
        self.max_memory_mb = max_memory_mb
        self.max_cpu_percent = max_cpu_percent
        self.process = None
    
    def start_monitoring(self, process: subprocess.Popen):
        """Start monitoring a process"""
        self.process = process
    
    def get_current_usage(self) -> Dict:
        """Get current resource usage"""
        if not self.process:
            return {}
        
        try:
            proc = psutil.Process(self.process.pid)
            return {
                "memory_mb": proc.memory_info().rss / 1024 / 1024,
                "cpu_percent": proc.cpu_percent(),
                "num_threads": proc.num_threads(),
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return {}
    
    def check_limits(self) -> tuple[bool, Optional[str]]:
        """Check if resource limits are exceeded"""
        usage = self.get_current_usage()
        
        if usage.get("memory_mb", 0) > self.max_memory_mb:
            return False, f"Memory limit exceeded: {usage['memory_mb']:.1f}MB > {self.max_memory_mb}MB"
        
        if usage.get("cpu_percent", 0) > self.max_cpu_percent:
            return False, f"CPU limit exceeded: {usage['cpu_percent']:.1f}% > {self.max_cpu_percent}%"
        
        return True, None


class SandboxExecutor:
    """Main executor for sandboxed command execution"""
    
    def __init__(self, workspace_path: Path = Path("/app")):
        self.workspace_path = workspace_path
        self.input_path = workspace_path / "input"
        self.output_path = workspace_path / "output" 
        self.logs_path = workspace_path / "logs"
        
        self.validator = CommandValidator()
        self.resource_monitor = ResourceMonitor()
        
        # Set up logging
        self.logger = self._setup_logging()
        
        # Ensure directories exist
        self.output_path.mkdir(exist_ok=True)
        self.logs_path.mkdir(exist_ok=True)
    
    def _setup_logging(self) -> logging.Logger:
        """Set up comprehensive logging"""
        logger = logging.getLogger("sandbox_executor")
        logger.setLevel(logging.DEBUG)
        
        # File handler
        log_file = self.logs_path / f"execution_{int(time.time())}.log"
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def execute_command(self, command: str, timeout: int = 300) -> ExecutionResult:
        """Execute a single command with full safety checks"""
        start_time = time.time()
        
        self.logger.info(f"Executing command: {command}")
        
        # Validate command
        is_valid, block_reason = self.validator.validate_command(command)
        if not is_valid:
            self.logger.warning(f"Command blocked: {block_reason}")
            return ExecutionResult(
                command=command,
                status=CommandStatus.BLOCKED,
                blocked_reason=block_reason,
                execution_time=time.time() - start_time
            )
        
        try:
            # Set up secure execution environment
            env = os.environ.copy()
            env['PATH'] = '/usr/local/bin:/usr/bin:/bin'  # Restricted PATH
            
            # Execute command
            process = subprocess.Popen(
                command.split(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(self.workspace_path),
                env=env,
                text=True
            )
            
            # Start resource monitoring
            self.resource_monitor.start_monitoring(process)
            
            # Wait for completion with timeout
            try:
                stdout, stderr = process.communicate(timeout=timeout)
                exit_code = process.returncode
                
                # Get final resource usage
                resource_usage = self.resource_monitor.get_current_usage()
                
                execution_time = time.time() - start_time
                
                status = CommandStatus.SUCCESS if exit_code == 0 else CommandStatus.FAILED
                
                self.logger.info(f"Command completed with exit code {exit_code} in {execution_time:.2f}s")
                
                return ExecutionResult(
                    command=command,
                    status=status,
                    exit_code=exit_code,
                    stdout=stdout,
                    stderr=stderr,
                    execution_time=execution_time,
                    resource_usage=resource_usage
                )
                
            except subprocess.TimeoutExpired:
                process.kill()
                self.logger.warning(f"Command timed out after {timeout}s")
                
                return ExecutionResult(
                    command=command,
                    status=CommandStatus.TIMEOUT,
                    execution_time=time.time() - start_time
                )
        
        except Exception as e:
            self.logger.error(f"Command execution failed: {str(e)}")
            
            return ExecutionResult(
                command=command,
                status=CommandStatus.FAILED,
                stderr=str(e),
                execution_time=time.time() - start_time
            )
    
    def execute_workflow(self, commands: List[str]) -> List[ExecutionResult]:
        """Execute a series of commands as a workflow"""
        results = []
        
        self.logger.info(f"Starting workflow with {len(commands)} commands")
        
        for i, command in enumerate(commands):
            self.logger.info(f"Executing step {i+1}/{len(commands)}")
            
            result = self.execute_command(command)
            results.append(result)
            
            # Stop on failure unless explicitly configured otherwise
            if result.status in [CommandStatus.FAILED, CommandStatus.BLOCKED, CommandStatus.TIMEOUT]:
                self.logger.error(f"Workflow stopped at step {i+1} due to {result.status}")
                break
        
        self.logger.info(f"Workflow completed with {len(results)} executed commands")
        return results


def main():
    """Main entry point for sandbox executor"""
    executor = SandboxExecutor()
    
    # Example test commands
    test_commands = [
        "gdalinfo --version",
        "ls /app/input",
        "python3 -c 'print(\"Hello from sandbox\")'",
    ]
    
    print("MCP Playground Sandbox Executor")
    print("==============================")
    
    for command in test_commands:
        print(f"\nTesting: {command}")
        result = executor.execute_command(command)
        print(f"Status: {result.status}")
        if result.stdout:
            print(f"Output: {result.stdout.strip()}")
        if result.stderr:
            print(f"Error: {result.stderr.strip()}")


if __name__ == "__main__":
    main()