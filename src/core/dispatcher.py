from __future__ import annotations
from typing import Dict, Optional
from domain_models import Task, ExecResult, Batch
from ports import TaskAPIServer, LoggerPort, DispatchError


class InMemoryTaskAPIServer(TaskAPIServer):
    """간단한 인메모리 큐. 실제 서비스는 DB/Redis로 교체."""
    def __init__(self, logger: LoggerPort):
        self.logger = logger
        self._queues: Dict[str, list[Task]] = {}     # device_id -> tasks
        self._results: Dict[str, ExecResult] = {}    # task_id -> result

    def enqueue_batch(self, device_id: str, tasks: list[Task]) -> Batch:
        q = self._queues.setdefault(device_id, [])
        q.extend(tasks)
        batch = Batch(id=f"batch-{device_id}-{len(q)}", task_ids=[t.id for t in tasks])
        self.logger.info(f"Enqueued {len(tasks)} tasks for {device_id}")
        return batch

    def next(self, device_id: str) -> Optional[Task]:
        q = self._queues.get(device_id, [])
        return q.pop(0) if q else None

    def finish(self, task_id: str, result: ExecResult) -> None:
        self._results[task_id] = result
        self.logger.info(f"Finish {task_id}: success={result.success}, fatal={result.fatal}")
