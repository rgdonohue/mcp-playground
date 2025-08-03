"""Structured logging system for MCP Playground workflows"""

import json
import logging
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import uuid


class LogLevel(Enum):
    """Log severity levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EventType(Enum):
    """Types of workflow events"""
    WORKFLOW_START = "workflow_start"
    WORKFLOW_END = "workflow_end"
    STEP_START = "step_start"
    STEP_END = "step_end"
    COMMAND_EXECUTION = "command_execution"
    AI_GENERATION = "ai_generation"
    VALIDATION = "validation"
    ERROR = "error"
    USER_ACTION = "user_action"
    SYSTEM_INFO = "system_info"


@dataclass
class LogEntry:
    """Structured log entry"""
    timestamp: str
    level: str
    event_type: str
    message: str
    execution_id: Optional[str] = None
    workflow_name: Optional[str] = None
    step_name: Optional[str] = None
    duration: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    error_details: Optional[Dict[str, Any]] = None


@dataclass
class WorkflowMetrics:
    """Metrics for a workflow execution"""
    execution_id: str
    workflow_name: str
    start_time: str
    end_time: Optional[str] = None
    total_duration: Optional[float] = None
    steps_completed: int = 0
    steps_failed: int = 0
    commands_executed: int = 0
    ai_calls: int = 0
    success: Optional[bool] = None


class StructuredLogger:
    """Structured logger for workflow events with JSON output"""
    
    def __init__(self, workflow_path: Path, execution_id: Optional[str] = None):
        self.workflow_path = Path(workflow_path)
        self.execution_id = execution_id or str(uuid.uuid4())[:8]
        self.logs_dir = self.workflow_path / "logs"
        self.logs_dir.mkdir(exist_ok=True)
        
        # Set up log files
        self.json_log_file = self.logs_dir / f"execution_{self.execution_id}.json"
        self.text_log_file = self.logs_dir / f"execution_{self.execution_id}.log"
        
        # Initialize metrics
        self.metrics = WorkflowMetrics(
            execution_id=self.execution_id,
            workflow_name="unknown",
            start_time=datetime.now().isoformat()
        )
        
        # Set up Python logger for text logs
        self.logger = logging.getLogger(f"mcp_playground.{self.execution_id}")
        self.logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # File handler for text logs
        file_handler = logging.FileHandler(self.text_log_file)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
        
        # Console handler for important messages
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(levelname)s - %(message)s')
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # Store all JSON log entries
        self.log_entries: List[LogEntry] = []
    
    def log_event(
        self,
        level: LogLevel,
        event_type: EventType,
        message: str,
        workflow_name: Optional[str] = None,
        step_name: Optional[str] = None,
        duration: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
        error_details: Optional[Dict[str, Any]] = None
    ):
        """Log a structured event"""
        
        # Create log entry
        entry = LogEntry(
            timestamp=datetime.now().isoformat(),
            level=level.value,
            event_type=event_type.value,
            message=message,
            execution_id=self.execution_id,
            workflow_name=workflow_name or self.metrics.workflow_name,
            step_name=step_name,
            duration=duration,
            metadata=metadata,
            error_details=error_details
        )
        
        # Store entry
        self.log_entries.append(entry)
        
        # Write to JSON log file
        self._write_json_entry(entry)
        
        # Write to text log
        log_message = message
        if step_name:
            log_message = f"[{step_name}] {log_message}"
        if duration:
            log_message += f" (took {duration:.2f}s)"
        
        # Map to Python logging levels
        python_level = {
            LogLevel.DEBUG: logging.DEBUG,
            LogLevel.INFO: logging.INFO,
            LogLevel.WARNING: logging.WARNING,
            LogLevel.ERROR: logging.ERROR,
            LogLevel.CRITICAL: logging.CRITICAL
        }[level]
        
        self.logger.log(python_level, log_message)
        
        # Update metrics
        self._update_metrics(event_type, workflow_name)
    
    def workflow_start(self, workflow_name: str, config: Dict[str, Any]):
        """Log workflow start"""
        self.metrics.workflow_name = workflow_name
        self.log_event(
            LogLevel.INFO,
            EventType.WORKFLOW_START,
            f"Starting workflow '{workflow_name}'",
            workflow_name=workflow_name,
            metadata={"config": config}
        )
    
    def workflow_end(self, success: bool, outputs: Optional[List[str]] = None):
        """Log workflow completion"""
        self.metrics.end_time = datetime.now().isoformat()
        self.metrics.success = success
        
        # Calculate total duration
        start_dt = datetime.fromisoformat(self.metrics.start_time)
        end_dt = datetime.fromisoformat(self.metrics.end_time)
        self.metrics.total_duration = (end_dt - start_dt).total_seconds()
        
        status = "completed successfully" if success else "failed"
        self.log_event(
            LogLevel.INFO if success else LogLevel.ERROR,
            EventType.WORKFLOW_END,
            f"Workflow {status}",
            duration=self.metrics.total_duration,
            metadata={"outputs": outputs, "metrics": asdict(self.metrics)}
        )
        
        # Write final metrics
        self._write_metrics()
    
    def step_start(self, step_name: str, command: Optional[str] = None):
        """Log step start"""
        metadata = {}
        if command:
            metadata["command"] = command
        
        self.log_event(
            LogLevel.INFO,
            EventType.STEP_START,
            f"Starting step: {step_name}",
            step_name=step_name,
            metadata=metadata
        )
    
    def step_end(self, step_name: str, success: bool, duration: float, output: Optional[str] = None):
        """Log step completion"""
        status = "completed" if success else "failed"
        
        if success:
            self.metrics.steps_completed += 1
        else:
            self.metrics.steps_failed += 1
        
        metadata = {}
        if output:
            metadata["output"] = output
        
        self.log_event(
            LogLevel.INFO if success else LogLevel.ERROR,
            EventType.STEP_END,
            f"Step {status}: {step_name}",
            step_name=step_name,
            duration=duration,
            metadata=metadata
        )
    
    def command_execution(
        self,
        command: str,
        success: bool,
        duration: float,
        output: Optional[str] = None,
        error: Optional[str] = None
    ):
        """Log command execution"""
        self.metrics.commands_executed += 1
        
        status = "succeeded" if success else "failed"
        error_details = None
        if error:
            error_details = {"error_message": error, "command": command}
        
        metadata = {"command": command}
        if output:
            metadata["output"] = output
        
        self.log_event(
            LogLevel.INFO if success else LogLevel.ERROR,
            EventType.COMMAND_EXECUTION,
            f"Command {status}: {command}",
            duration=duration,
            metadata=metadata,
            error_details=error_details
        )
    
    def ai_generation(
        self,
        model: str,
        prompt_length: int,
        response_length: int,
        duration: float,
        success: bool,
        tokens_used: Optional[int] = None
    ):
        """Log AI model interaction"""
        self.metrics.ai_calls += 1
        
        status = "succeeded" if success else "failed"
        metadata = {
            "model": model,
            "prompt_length": prompt_length,
            "response_length": response_length,
            "tokens_used": tokens_used
        }
        
        self.log_event(
            LogLevel.INFO if success else LogLevel.ERROR,
            EventType.AI_GENERATION,
            f"AI generation {status} using {model}",
            duration=duration,
            metadata=metadata
        )
    
    def validation_result(self, component: str, success: bool, issues: List[str]):
        """Log validation results"""
        level = LogLevel.INFO if success else LogLevel.WARNING
        message = f"Validation {('passed' if success else 'found issues')} for {component}"
        
        metadata = {"issues": issues} if issues else None
        
        self.log_event(
            level,
            EventType.VALIDATION,
            message,
            metadata=metadata
        )
    
    def error(self, error: Exception, context: Optional[str] = None):
        """Log an error with full details"""
        message = f"Error: {str(error)}"
        if context:
            message = f"{context} - {message}"
        
        error_details = {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context
        }
        
        self.log_event(
            LogLevel.ERROR,
            EventType.ERROR,
            message,
            error_details=error_details
        )
    
    def user_action(self, action: str, details: Optional[Dict[str, Any]] = None):
        """Log user actions"""
        self.log_event(
            LogLevel.INFO,
            EventType.USER_ACTION,
            f"User action: {action}",
            metadata=details
        )
    
    def system_info(self, info: Dict[str, Any]):
        """Log system information"""
        self.log_event(
            LogLevel.INFO,
            EventType.SYSTEM_INFO,
            "System information recorded",
            metadata=info
        )
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get a summary of the execution"""
        return {
            "execution_id": self.execution_id,
            "metrics": asdict(self.metrics),
            "log_files": {
                "json": str(self.json_log_file),
                "text": str(self.text_log_file)
            },
            "total_events": len(self.log_entries),
            "event_types": self._count_event_types()
        }
    
    def _write_json_entry(self, entry: LogEntry):
        """Write a single log entry to JSON file"""
        with open(self.json_log_file, 'a') as f:
            json.dump(asdict(entry), f)
            f.write('\n')
    
    def _write_metrics(self):
        """Write final metrics to separate file"""
        metrics_file = self.logs_dir / f"metrics_{self.execution_id}.json"
        with open(metrics_file, 'w') as f:
            json.dump(asdict(self.metrics), f, indent=2)
    
    def _update_metrics(self, event_type: EventType, workflow_name: Optional[str]):
        """Update metrics based on event"""
        if workflow_name and workflow_name != "unknown":
            self.metrics.workflow_name = workflow_name
    
    def _count_event_types(self) -> Dict[str, int]:
        """Count events by type"""
        counts = {}
        for entry in self.log_entries:
            counts[entry.event_type] = counts.get(entry.event_type, 0) + 1
        return counts


class LogAnalyzer:
    """Analyzer for workflow logs"""
    
    def __init__(self, logs_dir: Path):
        self.logs_dir = Path(logs_dir)
    
    def get_recent_executions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent workflow executions"""
        executions = []
        
        # Find all JSON log files
        json_files = list(self.logs_dir.glob("execution_*.json"))
        json_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        for json_file in json_files[:limit]:
            try:
                execution_id = json_file.stem.replace("execution_", "")
                
                # Read metrics if available
                metrics_file = self.logs_dir / f"metrics_{execution_id}.json"
                if metrics_file.exists():
                    with open(metrics_file, 'r') as f:
                        metrics = json.load(f)
                else:
                    metrics = {"execution_id": execution_id}
                
                # Add file info
                metrics["log_file"] = str(json_file)
                metrics["file_size"] = json_file.stat().st_size
                metrics["modified"] = datetime.fromtimestamp(
                    json_file.stat().st_mtime
                ).isoformat()
                
                executions.append(metrics)
                
            except Exception:
                # Skip corrupted files
                continue
        
        return executions
    
    def analyze_execution(self, execution_id: str) -> Dict[str, Any]:
        """Analyze a specific execution"""
        json_file = self.logs_dir / f"execution_{execution_id}.json"
        
        if not json_file.exists():
            raise FileNotFoundError(f"Log file not found: {json_file}")
        
        # Read all log entries
        entries = []
        with open(json_file, 'r') as f:
            for line in f:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        
        # Analyze entries
        analysis = {
            "execution_id": execution_id,
            "total_entries": len(entries),
            "event_types": {},
            "log_levels": {},
            "timeline": [],
            "errors": [],
            "performance": {}
        }
        
        # Count by type and level
        for entry in entries:
            event_type = entry.get("event_type", "unknown")
            level = entry.get("level", "unknown")
            
            analysis["event_types"][event_type] = analysis["event_types"].get(event_type, 0) + 1
            analysis["log_levels"][level] = analysis["log_levels"].get(level, 0) + 1
            
            # Collect errors
            if level == "ERROR":
                analysis["errors"].append({
                    "timestamp": entry.get("timestamp"),
                    "message": entry.get("message"),
                    "error_details": entry.get("error_details")
                })
            
            # Build timeline
            analysis["timeline"].append({
                "timestamp": entry.get("timestamp"),
                "event_type": event_type,
                "message": entry.get("message"),
                "duration": entry.get("duration")
            })
        
        # Performance analysis
        durations = [e.get("duration") for e in entries if e.get("duration")]
        if durations:
            analysis["performance"]["total_duration"] = sum(durations)
            analysis["performance"]["average_step_duration"] = sum(durations) / len(durations)
            analysis["performance"]["longest_step"] = max(durations)
            analysis["performance"]["shortest_step"] = min(durations)
        
        return analysis
    
    def get_error_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get summary of recent errors"""
        cutoff_time = datetime.now().timestamp() - (days * 24 * 3600)
        
        errors = []
        json_files = list(self.logs_dir.glob("execution_*.json"))
        
        for json_file in json_files:
            if json_file.stat().st_mtime < cutoff_time:
                continue
            
            try:
                with open(json_file, 'r') as f:
                    for line in f:
                        try:
                            entry = json.loads(line)
                            if entry.get("level") == "ERROR":
                                errors.append({
                                    "execution_id": entry.get("execution_id"),
                                    "timestamp": entry.get("timestamp"),
                                    "event_type": entry.get("event_type"),
                                    "message": entry.get("message"),
                                    "error_details": entry.get("error_details")
                                })
                        except json.JSONDecodeError:
                            continue
            except Exception:
                continue
        
        # Group errors by type
        error_types = {}
        for error in errors:
            error_type = error.get("event_type", "unknown")
            if error_type not in error_types:
                error_types[error_type] = []
            error_types[error_type].append(error)
        
        return {
            "total_errors": len(errors),
            "error_types": {k: len(v) for k, v in error_types.items()},
            "recent_errors": sorted(errors, key=lambda x: x["timestamp"], reverse=True)[:20],
            "time_range_days": days
        }