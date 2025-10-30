"""Logging configuration and utilities.

This module provides centralized logging setup for the entire application.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime


def setup_logger(
    name: str = "stock_correlation",
    level: str = "INFO",
    log_file: Optional[Path] = None,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """Set up a logger with console and optional file output.
    
    Args:
        name: Logger name
        level: Logging level ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
        log_file: Optional path to log file
        format_string: Custom format string (uses default if None)
        
    Returns:
        Configured logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers to avoid duplicates
    logger.handlers = []
    
    # Default format string
    if format_string is None:
        format_string = (
            "%(asctime)s | %(name)s | %(levelname)-8s | %(message)s"
        )
    
    formatter = logging.Formatter(format_string, datefmt="%Y-%m-%d %H:%M:%S")
    
    # Console handler with color support
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file is not None:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str = "stock_correlation") -> logging.Logger:
    """Get an existing logger or create a new one with default settings.
    
    Args:
        name: Logger name
        
    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)
    
    # If logger has no handlers, set up default configuration
    if not logger.handlers:
        logger = setup_logger(name)
    
    return logger


class UserStudyLogger:
    """Logger for user study sessions to track interactions and timings."""
    
    def __init__(
        self,
        participant_id: str,
        log_dir: Path = Path("logs/user_study")
    ):
        """Initialize user study logger.
        
        Args:
            participant_id: Unique identifier for participant
            log_dir: Directory to store logs
        """
        self.participant_id = participant_id
        self.session_start = datetime.now()
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create log file for this session
        timestamp = self.session_start.strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"{participant_id}_{timestamp}.log"
        
        # Set up dedicated logger
        self.logger = setup_logger(
            name=f"user_study_{participant_id}",
            log_file=self.log_file,
            format_string="%(asctime)s | %(message)s"
        )
        
        self.logger.info(f"Session started | Participant: {participant_id}")
    
    def log_task_start(self, task_id: str, task_description: str) -> None:
        """Log the start of a task.
        
        Args:
            task_id: Unique task identifier
            task_description: Description of the task
        """
        self.logger.info(
            f"TASK_START | {task_id} | {task_description}"
        )
    
    def log_task_end(
        self,
        task_id: str,
        success: bool,
        response: Optional[str] = None
    ) -> None:
        """Log the completion of a task.
        
        Args:
            task_id: Unique task identifier
            success: Whether task was completed successfully
            response: Participant's response to the task
        """
        status = "SUCCESS" if success else "FAILURE"
        response_str = f" | Response: {response}" if response else ""
        
        self.logger.info(
            f"TASK_END | {task_id} | {status}{response_str}"
        )
    
    def log_interaction(
        self,
        interaction_type: str,
        details: Optional[str] = None
    ) -> None:
        """Log a user interaction.
        
        Args:
            interaction_type: Type of interaction (e.g., 'slider_change', 'node_click')
            details: Additional details about the interaction
        """
        details_str = f" | {details}" if details else ""
        self.logger.info(f"INTERACTION | {interaction_type}{details_str}")
    
    def log_feedback(self, feedback: str) -> None:
        """Log user feedback.
        
        Args:
            feedback: User feedback text
        """
        self.logger.info(f"FEEDBACK | {feedback}")
    
    def log_session_end(self) -> None:
        """Log the end of the session."""
        session_duration = (datetime.now() - self.session_start).total_seconds()
        self.logger.info(
            f"Session ended | Duration: {session_duration:.2f} seconds"
        )

