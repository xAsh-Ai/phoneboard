from __future__ import annotations
from typing import Optional

from domain_models import ExecResult, Task
from ports import TaskAPIClient


class LocalTaskAPIClient(TaskAPIClient):
    """서버가 같은 프로세스에 있을 때 쓸 수 있는 단순 어댑터(테스트용)."""
    def __init__(self, server) -> None:
        self._server = server

    def get_next(self, device_id: str) -> Optional[Task]:
        return self._server.next(device_id)

    def post_finish(self, task_id: str, result: ExecResult) -> None:
        self._server.finish(task_id, result)
