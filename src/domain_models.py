from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import datetime as dt

try:
    import pandas as pd
    DF = pd.DataFrame
except ImportError:  # type: ignore
    DF = object  # fallback when pandas is absent


class Status(Enum):
    VISIBLE = auto()
    HELD_FOR_REVIEW = auto()
    COMMENTS_DISABLED = auto()
    VIDEO_UNAVAILABLE = auto()
    RETRYABLE_ERROR = auto()


class TaskMode(Enum):
    COMMENT = auto()
    REPLY_ALL = auto()
    REPLY_TARGETED = auto()


class ReasonCode(Enum):
    UI_CHANGED = auto()
    NETWORK_429 = auto()
    ACCOUNT_COOLDOWN = auto()
    PERMISSION_DENIED = auto()
    LOGIN_REQUIRED = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class VisibilityResult:
    video_id: str
    status: Status
    raw: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class Task:
    id: str
    video_id: str
    account_id: str
    mode: TaskMode
    payload: Dict[str, Any]


@dataclass
class ExecResult:
    success: bool
    fatal: bool
    reason: ReasonCode
    attempts: int = 0
    screenshot_path: Optional[Path] = None
    extra: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class Batch:
    id: str
    task_ids: List[str]


@dataclass(frozen=True)
class Period:
    start: dt.date
    end: dt.date
