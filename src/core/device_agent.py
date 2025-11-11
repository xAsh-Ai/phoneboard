from __future__ import annotations
import time
import threading
from pathlib import Path
from typing import Optional

from domain_models import Task, TaskMode, ExecResult
from ports import (
    TaskAPIClient, LoggerPort,
    CommentExecutor, ReplyAllExecutor, ReplyTargetExecutor,
    RetryPolicyPort, NetworkPolicyPort, ResultClassifierPort
)
from src.core.account_assignment import AccountAssignmentManager
from src.youtube.account_manager import GoogleAccount


class DeviceAgent:
    def __init__(
        self,
        device_id: str,
        api: TaskAPIClient,
        logger: LoggerPort,
        commenter: CommentExecutor,
        reply_all: ReplyAllExecutor,
        reply_target: ReplyTargetExecutor,
        retry: RetryPolicyPort,
        net: NetworkPolicyPort,
        classifier: ResultClassifierPort,
        account_assigner: Optional[AccountAssignmentManager] = None,  # Account pool integration
        session_injector: Optional['SessionInjector'] = None,  # NEW: Session injection support
    ):
        self.device_id = device_id
        self.api = api
        self.logger = logger
        self.commenter = commenter
        self.reply_all = reply_all
        self.reply_target = reply_target
        self.retry = retry
        self.net = net
        self.classifier = classifier
        self.account_assigner = account_assigner

        # NEW: Session management integration
        self.session_injector = session_injector
        if self.session_injector:
            self.logger.info(f"[{self.device_id}] Session injection enabled")

    def run_once(self) -> bool:
        task: Optional[Task] = self.api.get_next(self.device_id)
        if not task:
            self.logger.info(f"[{self.device_id}] No task")
            return False

        self.logger.info(f"[{self.device_id}] Executing task {task.id} ({task.mode.name})")

        # NEW: Check for existing session before task execution
        session_available = False
        if self.session_injector:
            session_available = self._check_session_availability()

        # Assign Google account from pool (if account assigner configured)
        assigned_account: Optional[GoogleAccount] = None
        if self.account_assigner:
            thread_id = f"{self.device_id}_{threading.current_thread().ident}"
            assigned_account = self.account_assigner.assign_account_for_task(
                task, self.device_id, thread_id
            )

            if assigned_account is None:
                # Pool exhausted - handle based on policy
                self.logger.error(
                    f"[{self.device_id}] Pool exhausted for task {task.id}. "
                    f"Task will be requeued."
                )
                # Requeue task for later execution
                self.api.enqueue(self.device_id, task)
                return False

            self.logger.info(
                f"[{self.device_id}] Assigned account {assigned_account.email} for task {task.id}"
            )

        self.net.apply_vpn(self.device_id)
        self.net.enforce_cooldown(task.account_id)

        attempt = 0
        result: ExecResult

        try:
            while True:
                attempt += 1

                # NEW: Pass session availability flag to executor
                result = self._execute(
                    task,
                    assigned_account,
                    session_available=session_available
                )

                result.attempts = attempt
                result = self.classifier.classify(result)

                if result.success or result.fatal or not self.retry.should_retry(result):
                    break

                backoff = self.retry.backoff_seconds(attempt)
                self.logger.warn(f"[{self.device_id}] Retry in {backoff}s (attempt={attempt})")
                time.sleep(backoff)

            self.api.post_finish(task.id, result)

            # NEW: Save session after successful execution (if using CDP)
            if result.success and self.session_injector and hasattr(self, '_last_browser_context'):
                self._save_session_after_execution()

            return True

        finally:
            # Always release account after execution (success or failure)
            if self.account_assigner and assigned_account:
                self.account_assigner.release_account(
                    assigned_account.email,
                    result.success if 'result' in locals() else False,
                    self.device_id
                )
                self.logger.info(
                    f"[{self.device_id}] Released account {assigned_account.email}"
                )

    def _check_session_availability(self) -> bool:
        """
        Check if device has valid session cookies available.

        Returns:
            bool: True if valid session exists
        """
        if not self.session_injector:
            return False

        try:
            has_session = self.session_injector.has_valid_session(self.device_id)

            if has_session:
                self.logger.info(
                    f"[{self.device_id}] Valid session found, will use cookies instead of auto-login"
                )
            else:
                self.logger.info(
                    f"[{self.device_id}] No valid session, will use auto-login"
                )

            return has_session

        except Exception as e:
            self.logger.error(f"[{self.device_id}] Session check failed: {e}")
            return False

    def _save_session_after_execution(self):
        """
        Save browser session cookies after successful task execution.

        This method should be called after successful CDP-based execution
        to persist the logged-in session for future use.
        """
        if not self.session_injector:
            return

        try:
            # This will be populated by CDP executors
            if hasattr(self, '_last_browser_context') and self._last_browser_context:
                # Note: This is async, so we'll need to handle it properly
                # For now, log that session should be saved
                self.logger.info(
                    f"[{self.device_id}] Session save requested (will be handled by executor)"
                )
        except Exception as e:
            self.logger.warning(
                f"[{self.device_id}] Failed to save session: {e}"
            )

    def _execute(
        self,
        task: Task,
        account: Optional[GoogleAccount] = None,
        session_available: bool = False
    ) -> ExecResult:
        """
        Execute task with optional Google account credentials and session injection.

        Args:
            task: Task to execute
            account: Google account assigned from pool (optional for backward compatibility)
            session_available: Whether valid session cookies are available

        Returns:
            ExecResult with execution outcome
        """
        # Pass session_available flag to executors that support it
        # CDP executors can check this flag to decide whether to inject cookies or auto-login

        # Store flag in task metadata for executors to access
        if not hasattr(task, 'metadata'):
            task.metadata = {}
        task.metadata['session_available'] = session_available
        task.metadata['session_injector'] = self.session_injector

        if task.mode == TaskMode.COMMENT:
            return self.commenter.post_comment(task.video_id, task.payload.get("comment", ""))
        elif task.mode == TaskMode.REPLY_ALL:
            return self.reply_all.reply_all(task.video_id, task.payload.get("reply", ""))
        elif task.mode == TaskMode.REPLY_TARGETED:
            return self.reply_target.reply_target(task.video_id, task.payload.get("matcher", {}), task.payload.get("reply", ""))
        else:
            # Unknown task mode - return fatal error
            from src.domain_models import ReasonCode
            return ExecResult(success=False, fatal=True, reason=ReasonCode.UNKNOWN)
