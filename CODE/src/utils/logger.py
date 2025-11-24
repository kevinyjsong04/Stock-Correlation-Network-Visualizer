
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

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))


    logger.handlers = []


    if format_string is None:
        format_string = (
            "%(asctime)s | %(name)s | %(levelname)-8s | %(message)s"
        )

    formatter = logging.Formatter(format_string, datefmt="%Y-%m-%d %H:%M:%S")


    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


    if log_file is not None:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger

def get_logger(name: str = "stock_correlation") -> logging.Logger:
    logger = logging.getLogger(name)


    if not logger.handlers:
        logger = setup_logger(name)

    return logger

class UserStudyLogger:

    def __init__(
        self,
        participant_id: str,
        log_dir: Path = Path("logs/user_study")
    ):
        self.participant_id = participant_id
        self.session_start = datetime.now()
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)


        timestamp = self.session_start.strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"{participant_id}_{timestamp}.log"


        self.logger = setup_logger(
            name=f"user_study_{participant_id}",
            log_file=self.log_file,
            format_string="%(asctime)s | %(message)s"
        )

        self.logger.info(f"Session started | Participant: {participant_id}")

    def log_task_start(self, task_id: str, task_description: str) -> None:
        self.logger.info(
            f"TASK_START | {task_id} | {task_description}"
        )

    def log_task_end(
        self,
        task_id: str,
        success: bool,
        response: Optional[str] = None
    ) -> None:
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
        details_str = f" | {details}" if details else ""
        self.logger.info(f"INTERACTION | {interaction_type}{details_str}")

    def log_feedback(self, feedback: str) -> None:
        self.logger.info(f"FEEDBACK | {feedback}")

    def log_session_end(self) -> None:
        session_duration = (datetime.now() - self.session_start).total_seconds()
        self.logger.info(
            f"Session ended | Duration: {session_duration:.2f} seconds"
        )