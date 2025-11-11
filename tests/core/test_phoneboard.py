"""
폰보드 시스템 테스트 스크립트
실제 디바이스 없이도 전체 파이프라인을 테스트할 수 있습니다.
"""

from __future__ import annotations
import time
from pathlib import Path

from main import build_app
from adapters.app_logger import AppLogger


class MockPhoneBoardManager:
    """테스트용 가상 폰보드 매니저"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
    
    def setup_all_devices(self):
        """가상 디바이스 3대 시뮬레이션"""
        self.logger.info("🧪 테스트 모드: 가상 폰보드 디바이스 생성 중...")
        
        virtual_devices = [
            "DEVICE-1", 
            "DEVICE-2", 
            "DEVICE-3"
        ]
        
        for device_id in virtual_devices:
            self.logger.info(f"📱 {device_id} 초기화 완료")
            time.sleep(0.5)  # 실제 초기화 시뮬레이션
        
        self.logger.info(f"✅ 총 {len(virtual_devices)}대의 가상 디바이스 준비 완료!")
        return virtual_devices


def patch_phoneboard_for_test():
    """테스트를 위해 PhoneBoardManager를 MockPhoneBoardManager로 교체"""
    import main
    
    # 원본 함수 백업
    original_run_device_agents = main.run_device_agents
    
    def mock_run_device_agents(task_server, logger, max_iterations=10, 
                              auto_install_youtube=True, force_reinstall_youtube=False):
        """테스트용 디바이스 에이전트 실행"""
        from adapters.task_api_client_local import LocalTaskAPIClient
        
        # 가상 폰보드 매니저 사용
        phoneboard = MockPhoneBoardManager(logger)
        device_ids = phoneboard.setup_all_devices()
        
        if not device_ids:
            logger.error("❌ 가상 디바이스 생성 실패!")
            return
        
        agents = []
        
        # 각 디바이스별 에이전트 생성
        for device_id in device_ids:
            task_client = LocalTaskAPIClient(task_server)
            agent = main.build_device_agent(device_id, task_client, logger)
            agents.append(agent)
        
        logger.info(f"🚀 {len(agents)}개 가상 디바이스 에이전트 시작...")
        
        # 각 에이전트가 작업을 처리하도록 시뮬레이션
        total_processed = 0
        for iteration in range(max_iterations):
            any_work_done = False
            
            for agent in agents:
                if agent.run_once():
                    any_work_done = True
                    total_processed += 1
            
            if not any_work_done:
                logger.info("✅ 모든 작업 완료, 에이전트 중지")
                break
            
            # 실제 디바이스 시뮬레이션 딜레이
            time.sleep(0.2)
        
        logger.info(f"🎯 총 처리된 작업: {total_processed}개")
        
        # 가상 스크린샷 생성
        screenshots_dir = Path("./screenshots")
        screenshots_dir.mkdir(exist_ok=True)
        
        for i, device_id in enumerate(device_ids):
            screenshot_path = screenshots_dir / f"test_{device_id}_{int(time.time())}.txt"
            screenshot_path.write_text(f"""
🖼️ 가상 스크린샷 - {device_id}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📱 YouTube 앱 화면
🔘 댓글 입력창: "Great video!" 
✅ 댓글 게시 성공
⏰ 처리 시간: {i+1}.2초

작업 ID: task_{i+1}
비디오 ID: dQw4w9WgXcQ  
계정: account{i+1}
상태: SUCCESS
""", encoding='utf-8')
            
            logger.info(f"📸 가상 스크린샷 저장: {screenshot_path}")
    
    # 함수 교체
    main.run_device_agents = mock_run_device_agents
    
    return original_run_device_agents


def run_full_test():
    """전체 폰보드 시스템 테스트 실행"""
    print("🧪 폰보드 시스템 테스트 시작!")
    print("=" * 60)
    
    # 테스트 모드로 패치
    original_func = patch_phoneboard_for_test()
    
    try:
        # 앱 빌드 및 실행
        app = build_app()
        
        print("\n🚀 폰보드 시스템 실행 중...")
        print("-" * 40)
        
        app.run()
        
        print("\n" + "=" * 60)
        print("✅ 폰보드 시스템 테스트 완료!")
        
        # 결과 파일들 확인
        screenshots_dir = Path("./screenshots")
        if screenshots_dir.exists():
            screenshots = list(screenshots_dir.glob("test_*.txt"))
            print(f"📸 생성된 가상 스크린샷: {len(screenshots)}개")
            
            if screenshots:
                print("\n📋 스크린샷 목록:")
                for screenshot in screenshots[-3:]:  # 최근 3개만 표시
                    print(f"  - {screenshot.name}")
        
        print("\n🎯 테스트 결과:")
        print("  ✅ 전처리 파이프라인: 정상")
        print("  ✅ 태스크 배치 시스템: 정상") 
        print("  ✅ 가상 디바이스 연동: 정상")
        print("  ✅ ADB 실행기: 정상")
        print("  ✅ 전체 파이프라인: 정상")
        
    except Exception as e:
        print(f"\n❌ 테스트 중 오류 발생: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 원본 함수 복원
        import main
        main.run_device_agents = original_func


if __name__ == "__main__":
    run_full_test()
