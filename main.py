from __future__ import annotations
from pathlib import Path

from adapters.app_logger import AppLogger
from adapters.task_api_client_local import LocalTaskAPIClient
from dispatcher import InMemoryTaskAPIServer
from ports import Paths
from preprocess import (
    PreprocessPipeline, DefaultSheetLoader, DefaultSchemaValidator,
    DefaultVideoIdService, DefaultVisibilityService
)
from mapping_join import DefaultMappingRepo, DefaultJoiner
from batching import TaskBatcher
from reporting_ops import SimpleReportAggregator, SimpleDashboardService, SimpleTuner
from orchestrator import Orchestrator
from executors import AppiumYouTubeExecutor, ADBYouTubeExecutor
from policies import ExponentialRetryPolicy, DefaultNetworkPolicy, DefaultResultClassifier


class CLIGUI:
    def show_info(self, message: str) -> None: print("[INFO]", message)
    def show_warning(self, message: str) -> None: print("[WARN]", message)
    def show_error(self, message: str) -> None: print("[ERROR]", message)


def build_app():
    logger = AppLogger()
    gui = CLIGUI()
    paths = Paths(
        input_dir=Path("./01_input"),
        output_dir=Path("./03_output"),
        temp_dir=Path("./.tmp"),
        mapping_campaign=Path("./00_mapping/campaign.xlsx"),
        mapping_pricing=Path("./00_mapping/pricing.xlsx"),
    )

    # A) 전처리
    loader = DefaultSheetLoader()
    validator = DefaultSchemaValidator(required={"youtube_sample": ["videoUrl", "accountId", "comment", "replyMode", "note"]})
    vid = DefaultVideoIdService()
    vis = DefaultVisibilityService()
    preprocess = PreprocessPipeline(loader, validator, vid, vis, reporter=_NullReporter(), logger=logger)

    # 매핑/조인
    repo = DefaultMappingRepo(paths.mapping_campaign, paths.mapping_pricing, logger)
    joiner = DefaultJoiner(repo, logger)

    # 배치/디스패치
    batcher = TaskBatcher(logger)
    task_server = InMemoryTaskAPIServer(logger)
    task_client = LocalTaskAPIClient(task_server)

    # 리포팅/운영
    aggregator = SimpleReportAggregator()
    dashboard = SimpleDashboardService(paths.output_dir, logger)
    tuner = SimpleTuner(logger)

    app = Orchestrator(
        paths, gui, logger,
        preprocess, repo, joiner, batcher,
        task_server, task_client,
        aggregator, dashboard, tuner
    )
    return app


def build_device_agent(device_id: str, task_client: LocalTaskAPIClient, logger: AppLogger) -> 'DeviceAgent':
    """디바이스 에이전트 빌드"""
    from device_agent import DeviceAgent
    
    # 실행기들 (Phase 1: 실제 ADB 기반!)
    commenter = ADBYouTubeExecutor(device_id)  # 실제 ADB 실행기
    reply_all = ADBYouTubeExecutor(device_id)  # ADB 기반 답글 실행기
    reply_target = ADBYouTubeExecutor(device_id)  # ADB 기반 타겟 답글
    
    # 정책들
    retry_policy = ExponentialRetryPolicy(base_seconds=2, factor=2, max_attempts=3)
    network_policy = DefaultNetworkPolicy()
    classifier = DefaultResultClassifier()
    
    return DeviceAgent(
        device_id=device_id,
        api=task_client,
        logger=logger,
        commenter=commenter,
        reply_all=reply_all,
        reply_target=reply_target,
        retry=retry_policy,
        net=network_policy,
        classifier=classifier
    )


def run_device_agents(task_server: InMemoryTaskAPIServer, logger: AppLogger, max_iterations: int = 10, 
                      auto_install_youtube: bool = True, force_reinstall_youtube: bool = False):
    """실제 폰보드 디바이스들로 에이전트 실행 (YouTube 자동 설치 포함)"""
    from adapters.task_api_client_local import LocalTaskAPIClient
    from phoneboard_manager import PhoneBoardManager
    
    # 실제 폰보드 디바이스 스캔 및 설정 (YouTube 자동 설치 포함)
    phoneboard = PhoneBoardManager(logger)
    device_ids = phoneboard.setup_all_devices(
        auto_install_youtube=auto_install_youtube, 
        force_reinstall=force_reinstall_youtube
    )
    
    if not device_ids:
        logger.error("❌ 연결된 폰보드 디바이스가 없습니다!")
        logger.info("📱 해결 방법:")
        logger.info("1. USB 케이블로 Android 디바이스 연결")
        logger.info("2. 개발자 옵션 > USB 디버깅 활성화")
        logger.info("3. 'adb devices' 명령어로 연결 확인")
        return
    
    agents = []
    
    # 각 디바이스별 에이전트 생성
    for device_id in device_ids:
        task_client = LocalTaskAPIClient(task_server)
        agent = build_device_agent(device_id, task_client, logger)
        agents.append(agent)
    
    logger.info(f"Starting {len(agents)} device agents...")
    
    # 각 에이전트가 작업을 처리하도록 시뮬레이션
    total_processed = 0
    for iteration in range(max_iterations):
        any_work_done = False
        
        for agent in agents:
            if agent.run_once():
                any_work_done = True
                total_processed += 1
        
        if not any_work_done:
            logger.info("No more tasks available, stopping agents")
            break
        
        # 간단한 딜레이 (실제로는 각 디바이스가 독립적으로 실행)
        import time
        time.sleep(0.1)
    
    logger.info(f"Device agents completed. Total tasks processed: {total_processed}")


class _NullReporter:
    def write_csv(self, df, path): return path
    def publish_dashboard(self, df): ...
    def summary(self, df): return {}


if __name__ == "__main__":
    app = build_app()
    app.run()
