from __future__ import annotations
from pathlib import Path
from typing import Optional

from ports import (
    Paths, GUI, LoggerPort,
    TaskAPIServer, TaskAPIClient,
    ReportAggregatorPort, DashboardServicePort, TunerPort
)
from preprocess import PreprocessPipeline
from mapping_join import DefaultMappingRepo, DefaultJoiner
from batching import TaskBatcher
from dispatcher import InMemoryTaskAPIServer
from adapters.task_api_client_local import LocalTaskAPIClient

# NEW: Account pool integration
from src.youtube.account_manager import AccountManager
from src.core.account_assignment import AccountAssignmentManager, AssignmentStrategy, ExhaustionPolicy
from src.core.pool_monitor import PoolMonitor


class Orchestrator:
    def __init__(
        self,
        paths: Paths,
        gui: GUI,
        logger: LoggerPort,
        preprocess: PreprocessPipeline,
        repo: DefaultMappingRepo,
        joiner: DefaultJoiner,
        batcher: TaskBatcher,
        task_server: TaskAPIServer,
        task_client: TaskAPIClient,
        aggregator: ReportAggregatorPort,
        dashboard: DashboardServicePort,
        tuner: TunerPort,
        # NEW: Account pool integration (optional for backward compatibility)
        account_manager: Optional[AccountManager] = None,
        enable_account_pool: bool = False,
    ):
        self.paths = paths
        self.gui = gui
        self.logger = logger
        self.preprocess = preprocess
        self.repo = repo
        self.joiner = joiner
        self.batcher = batcher
        self.task_server = task_server
        self.task_client = task_client
        self.aggregator = aggregator
        self.dashboard = dashboard
        self.tuner = tuner

        # NEW: Account pool integration
        self.account_manager = account_manager
        self.enable_account_pool = enable_account_pool
        self.account_assigner: Optional[AccountAssignmentManager] = None
        self.pool_monitor: Optional[PoolMonitor] = None

        # Initialize account pool if enabled
        if self.enable_account_pool and self.account_manager:
            self._initialize_account_pool()

    def run(self) -> None:
        # A) 전처리
        merged = self.preprocess.run(self.paths.input_dir)

        # 매핑 로드/조인 (테스트 모드에서는 스킵)
        try:
            self.repo.reload()
            joined = self.joiner.inner_join(merged, on_keys=["campaign_id", "sku"])
            if len(joined) == 0:
                self.logger.warning("No data after join, using original merged data")
                joined = merged
        except Exception as e:
            self.logger.warning(f"Mapping/join failed: {e}, using original merged data")
            joined = merged

        # 배치 생성 + 서버 큐 적재
        device_tasks = self.batcher.create(joined)
        
        # 실제 태스크가 있는 디바이스만 큐에 적재
        total_enqueued = 0
        for device_id, tasks in device_tasks.items():
            if tasks:  # 태스크가 있는 경우만
                self.task_server.enqueue_batch(device_id, tasks)
                total_enqueued += len(tasks)
            else:
                self.logger.debug(f"No tasks for {device_id}")
        
        self.logger.info(f"Total {total_enqueued} tasks enqueued across {len([d for d, t in device_tasks.items() if t])} devices")

        # NEW: Session Health Check (Option 1: Session Cookie Approach)
        self.logger.info("Checking session health for all devices...")
        session_status = self._check_session_status()
        for device_id, status in session_status.items():
            if status['has_session']:
                self.logger.info(f"[{device_id}] ✓ Valid session found, will use cookies")
            else:
                self.logger.warning(f"[{device_id}] ⚠ No session, will attempt auto-login")

        # 실제 디바이스 에이전트들 실행
        self.logger.info("Tasks enqueued. Starting device agents...")

        # 디바이스 에이전트들 실행 (YouTube 자동 설치 포함)
        from main import run_device_agents
        execution_results = run_device_agents(
            self.task_server,
            self.logger,
            max_iterations=20,
            auto_install_youtube=True,  # YouTube 자동 설치 활성화
            force_reinstall_youtube=False,  # 기존 설치가 있으면 재사용
            session_status=session_status  # NEW: Pass session info to device agents
        )

        # C) 리포트 & 피드백
        preprocess_df = merged

        # 실행 결과를 DataFrame으로 변환
        exec_df = self._collect_execution_results(execution_results, device_tasks)

        report_df = self.aggregator.aggregate(preprocess_df, exec_df)
        metrics = self.aggregator.stats(report_df)
        self.dashboard.publish_metrics(metrics)
        self.tuner.tune_cooldowns(metrics)

        # NEW: Stop pool monitor if running
        if self.pool_monitor and self.pool_monitor.is_running():
            self.pool_monitor.stop()
            self.logger.info("Pool monitor stopped")

    def _initialize_account_pool(self):
        """Initialize account pool components"""
        try:
            # Load configuration
            config_path = "config/account_assignment_strategy.json"

            # Create AccountAssignmentManager
            self.account_assigner = AccountAssignmentManager(
                account_manager=self.account_manager,
                strategy=AssignmentStrategy.DEVICE_AFFINITY,  # Recommended default
                exhaustion_policy=ExhaustionPolicy.QUEUE,     # Graceful degradation
                low_pool_threshold=0.2,
                config_path=config_path,
                metrics_enabled=True
            )

            # Create and start PoolMonitor
            self.pool_monitor = PoolMonitor(
                assignment_manager=self.account_assigner,
                check_interval=30,
                alert_callbacks=[self._pool_alert_callback],
                history_size=100
            )
            self.pool_monitor.start()

            # Pre-flight pool health check
            pool_status = self.account_assigner.get_pool_status()
            self.logger.info(
                f"Account pool initialized: {pool_status.available_accounts}/"
                f"{pool_status.total_accounts} available "
                f"(utilization: {pool_status.utilization_rate:.1%})"
            )

            if pool_status.available_accounts == 0:
                self.logger.critical("Pool exhausted at startup - no accounts available!")
            elif pool_status.low_threshold_reached:
                self.logger.warning(
                    f"Pool low at startup: {pool_status.available_accounts}/"
                    f"{pool_status.total_accounts} available"
                )

        except Exception as e:
            self.logger.error(f"Failed to initialize account pool: {e}", exc_info=True)
            self.enable_account_pool = False

    def _pool_alert_callback(self, alert: dict, snapshot):
        """Callback for pool health alerts"""
        # Log alert to orchestrator logger
        if alert["level"] == "CRITICAL":
            self.logger.critical(f"Pool Alert: {alert['message']}")
        elif alert["level"] == "WARNING":
            self.logger.warning(f"Pool Alert: {alert['message']}")

        # TODO: Integration with GUI notification system
        # if self.gui:
        #     self.gui.show_pool_alert(alert)

    def get_account_assigner(self) -> Optional[AccountAssignmentManager]:
        """Get the account assignment manager (for DeviceAgent injection)"""
        return self.account_assigner if self.enable_account_pool else None

    def get_pool_status_summary(self) -> dict:
        """Get comprehensive pool status summary"""
        if not self.pool_monitor:
            return {"status": "DISABLED", "message": "Account pool not enabled"}

        return self.pool_monitor.get_health_summary()

    def export_pool_metrics(self, output_path: str):
        """Export account pool metrics to JSON file"""
        if self.account_assigner:
            self.account_assigner.export_metrics_to_json(output_path)
            self.logger.info(f"Pool metrics exported to {output_path}")
        else:
            self.logger.warning("Account pool not enabled - no metrics to export")

    def _collect_execution_results(self, execution_results, device_tasks) -> DF:
        """실행 결과를 DataFrame으로 수집"""
        import pandas as pd
        from datetime import datetime

        results_list = []

        # execution_results가 딕셔너리 형태로 반환된다고 가정
        # 형식: {device_id: [task_result1, task_result2, ...]}
        if execution_results and isinstance(execution_results, dict):
            for device_id, task_results in execution_results.items():
                for task_result in task_results:
                    results_list.append({
                        'device_id': device_id,
                        'task_id': task_result.get('task_id', 'unknown'),
                        'video_id': task_result.get('video_id', ''),
                        'account_id': task_result.get('account_id', ''),
                        'action_type': task_result.get('action_type', ''),
                        'success': task_result.get('success', False),
                        'reason': task_result.get('reason', 'UNKNOWN'),
                        'fatal': task_result.get('fatal', False),
                        'attempts': task_result.get('attempts', 1),
                        'timestamp': task_result.get('timestamp', datetime.now()),
                        'execution_time': task_result.get('execution_time', 0.0)
                    })
        else:
            # execution_results가 None이거나 빈 경우, 태스크 정보만 수집
            self.logger.warning("No execution results returned, creating empty result DataFrame")
            for device_id, tasks in device_tasks.items():
                for task in tasks:
                    results_list.append({
                        'device_id': device_id,
                        'task_id': getattr(task, 'id', 'unknown'),
                        'video_id': getattr(task, 'video_id', ''),
                        'account_id': getattr(task, 'account_id', ''),
                        'action_type': getattr(task, 'action_type', ''),
                        'success': False,
                        'reason': 'NOT_EXECUTED',
                        'fatal': False,
                        'attempts': 0,
                        'timestamp': datetime.now(),
                        'execution_time': 0.0
                    })

        if results_list:
            exec_df = pd.DataFrame(results_list)
            self.logger.info(f"Collected {len(exec_df)} execution results")
            return exec_df
        else:
            self.logger.warning("No execution results to collect")
            return pd.DataFrame()
