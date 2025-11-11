from __future__ import annotations
from pathlib import Path
import logging
from typing import Optional

from src.domain_models import ExecResult, Task
from src.ports import LoggerPort, TaskAPIClient


class AppLogger(LoggerPort):
    def __init__(self) -> None:
        logging.basicConfig(level=logging.INFO)
        self._logs: list[str] = []

    def debug(self, msg: str, **extra) -> None:
        logging.debug(msg)
        self._logs.append(msg)

    def info(self, msg: str, **extra) -> None:
        logging.info(msg)
        self._logs.append(msg)

    def warn(self, msg: str, **extra) -> None:
        logging.warning(msg)
        self._logs.append(msg)
    
    def warning(self, msg: str, **extra) -> None:
        """warn의 별칭"""
        self.warn(msg, **extra)

    def error(self, msg: str, **extra) -> None:
        logging.error(msg)
        self._logs.append(msg)

    def log(self, msg: str, **extra) -> None:
        """General logging method - defaults to info level"""
        self.info(msg, **extra)

    # 🆕 GUI compatibility wrapper methods
    def log_info(self, msg: str, **extra) -> None:
        """Wrapper for info() - GUI compatibility"""
        self.info(msg, **extra)
    
    def log_error(self, msg: str, **extra) -> None:
        """Wrapper for error() - GUI compatibility"""
        self.error(msg, **extra)
    
    def log_warning(self, msg: str, **extra) -> None:
        """Wrapper for warning() - GUI compatibility"""
        self.warning(msg, **extra)
    
    def log_success(self, msg: str, **extra) -> None:
        """Success message - logs as info with prefix"""
        self.info(f"[SUCCESS] {msg}", **extra)

    def attach(self, task_id: str, file_path: Path) -> None:
        logging.info(f"[attach] {task_id} -> {file_path}")

    def export_to(self, path: Path) -> Path:
        path.write_text("\n".join(self._logs), encoding="utf-8")
        return path
