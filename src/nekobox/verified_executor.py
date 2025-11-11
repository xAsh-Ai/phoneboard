"""
NekoBox 검증된 좌표 실행 엔진
3중 검증 시스템으로 불확실성 제거
"""

import subprocess
import time
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from adapters.app_logger import AppLogger
from nekobox.verification_system import VerificationSystem, UIElementExtractor
from nekobox.ui_strategies import ProxyProfile


@dataclass
class Checkpoint:
    """체크포인트"""
    step: int
    step_name: str
    timestamp: float
    screenshot_path: Optional[str] = None
    ui_dump_path: Optional[str] = None


class VerifiedCoordinateExecutor:
    """검증된 좌표 기반 실행기"""

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger
        self.verification_system = VerificationSystem(device_id, logger)
        self.extractor = UIElementExtractor(device_id, logger)
        self.checkpoints: List[Checkpoint] = []
        self.debug_dir = Path("debug_screenshots")
        self.debug_dir.mkdir(exist_ok=True)

    def execute_workflow(self, dataset: Dict, profile: ProxyProfile) -> bool:
        """워크플로우 실행 (3중 검증)"""
        try:
            self.logger.info("="*80)
            self.logger.info("검증된 워크플로우 실행 시작")
            self.logger.info("="*80)

            workflow = dataset.get('workflow', [])
            if not workflow:
                self.logger.error("Empty workflow")
                return False

            for step in workflow:
                step_num = step.get('step', 0)
                step_name = step.get('name', 'unknown')

                self.logger.info(f"\n{'='*60}")
                self.logger.info(f"Step {step_num}: {step_name}")
                self.logger.info(f"{'='*60}")

                success = self._execute_step(step, profile)

                if not success:
                    self.logger.error(f"✗ Step {step_num} failed")

                    # 복구 시도
                    if self._attempt_recovery(step):
                        self.logger.info(f"→ Recovery successful, retrying step {step_num}...")
                        success = self._execute_step(step, profile)

                    if not success:
                        self.logger.error(f"✗ Step {step_num} failed after recovery")
                        return False

                self.logger.info(f"✓ Step {step_num} completed successfully")

                # 체크포인트 저장
                self._save_checkpoint(step_num, step_name)

            self.logger.info("\n" + "="*80)
            self.logger.info("✓ Workflow completed successfully!")
            self.logger.info("="*80)
            return True

        except Exception as e:
            self.logger.error(f"Workflow execution error: {e}")
            return False

    def _execute_step(self, step: Dict, profile: ProxyProfile) -> bool:
        """단일 스텝 실행 (3-Phase 검증)"""
        try:
            step_num = step.get('step', 0)
            step_name = step.get('name', 'unknown')

            # ===== PHASE 1: Pre-Click 검증 =====
            self.logger.info(f"[1/4] Pre-click verification...")

            if 'pre_verification' in step:
                success, message = self.verification_system.verify_pre_conditions(
                    step['pre_verification']
                )
                if not success:
                    self.logger.error(f"  ✗ Pre-verification failed: {message}")
                    self._save_debug_screenshot(f"pre_fail_step{step_num}")
                    return False

                self.logger.info(f"  ✓ Pre-conditions verified")

            # ===== PHASE 2: Target 검증 및 좌표 추출 =====
            self.logger.info(f"[2/4] Target verification...")

            if 'click_target' not in step:
                self.logger.error(f"  ✗ No click_target defined")
                return False

            success, coords, message = self.verification_system.verify_and_get_target(
                step['click_target']
            )

            if not success:
                self.logger.error(f"  ✗ Target verification failed: {message}")
                self._save_debug_screenshot(f"target_fail_step{step_num}")
                return False

            self.logger.info(f"  ✓ Target found at ({coords['x']}, {coords['y']})")

            # Before 상태 캡처
            before_dump = self.extractor.capture_ui_dump()
            before_screenshot = self._capture_screenshot_to_file(f"step{step_num}_before")

            # ===== PHASE 3: 클릭 실행 =====
            self.logger.info(f"[3/4] Executing click...")

            if not self._tap_coordinates(coords['x'], coords['y']):
                self.logger.error(f"  ✗ Click execution failed")
                return False

            self.logger.info(f"  ✓ Clicked at ({coords['x']}, {coords['y']})")

            # ===== PHASE 4: Post-Click 검증 =====
            self.logger.info(f"[4/4] Post-click verification...")

            if 'post_verification' in step:
                success, message = self.verification_system.verify_post_conditions(
                    step['post_verification'],
                    before_dump
                )

                if not success:
                    self.logger.error(f"  ✗ Post-verification failed: {message}")
                    self._save_debug_screenshot(f"post_fail_step{step_num}")
                    return False

                self.logger.info(f"  ✓ Post-conditions verified")

            # After 스크린샷
            self._capture_screenshot_to_file(f"step{step_num}_after")

            # 동적 입력 처리 (서버, 포트, 인증 정보)
            if step.get('input_required'):
                self.logger.info(f"[INPUT] Processing dynamic input...")
                if not self._handle_dynamic_input(step, profile):
                    self.logger.error(f"  ✗ Dynamic input failed")
                    return False
                self.logger.info(f"  ✓ Dynamic input completed")

            return True

        except Exception as e:
            self.logger.error(f"Step execution error: {e}")
            return False

    def _tap_coordinates(self, x: int, y: int) -> bool:
        """좌표 탭"""
        try:
            result = subprocess.run(
                ["adb", "-s", self.device_id, "shell", "input", "tap", str(x), str(y)],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception as e:
            self.logger.error(f"Tap error: {e}")
            return False

    def _handle_dynamic_input(self, step: Dict, profile: ProxyProfile) -> bool:
        """동적 입력 처리 (서버, 포트, 인증)"""
        try:
            input_type = step.get('input_type')

            if input_type == 'server':
                return self._input_text(profile.server)
            elif input_type == 'port':
                return self._input_text(str(profile.port))
            elif input_type == 'username':
                if profile.username:
                    return self._input_text(profile.username)
                return True  # 선택사항
            elif input_type == 'password':
                if profile.password:
                    return self._input_text(profile.password)
                return True  # 선택사항

            return True

        except Exception as e:
            self.logger.error(f"Dynamic input error: {e}")
            return False

    def _input_text(self, text: str, use_clipboard: bool = None) -> bool:
        """텍스트 입력"""
        try:
            # 자동 판단: 길거나 ASCII가 아니면 클립보드 사용
            if use_clipboard is None:
                use_clipboard = len(text) > 50 or not text.isascii()

            if use_clipboard:
                # 클립보드 방식
                escaped = text.replace('"', '\\"').replace("'", "\\'")

                # 클립보드에 복사
                result = subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "am", "broadcast",
                     "-a", "clipper.set", "-e", "text", f'"{escaped}"'],
                    capture_output=True,
                    timeout=5
                )

                time.sleep(0.3)

                # 붙여넣기
                subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "input", "keyevent", "KEYCODE_PASTE"],
                    capture_output=True,
                    timeout=5
                )
            else:
                # 직접 입력 (ASCII만)
                escaped = text.replace(' ', '%s').replace('&', '\\&')
                result = subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "input", "text", escaped],
                    capture_output=True,
                    timeout=10
                )

            time.sleep(0.5)
            return True

        except Exception as e:
            self.logger.error(f"Text input error: {e}")
            return False

    def _save_checkpoint(self, step: int, step_name: str):
        """체크포인트 저장"""
        screenshot_path = self._capture_screenshot_to_file(f"checkpoint_step{step}")

        checkpoint = Checkpoint(
            step=step,
            step_name=step_name,
            timestamp=time.time(),
            screenshot_path=screenshot_path
        )

        self.checkpoints.append(checkpoint)

    def _attempt_recovery(self, step: Dict) -> bool:
        """복구 시도"""
        try:
            recovery = step.get('recovery', {})
            strategy = recovery.get('strategy', 'back_and_retry')
            max_retries = recovery.get('max_retries', 2)

            if max_retries <= 0:
                self.logger.warning("No retries left")
                return False

            self.logger.info(f"[RECOVERY] Attempting recovery: {strategy}")

            if strategy == 'back_and_retry':
                # Back 버튼
                subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "input", "keyevent", "KEYCODE_BACK"],
                    capture_output=True,
                    timeout=5
                )
                time.sleep(2)

                # 재시도 횟수 감소
                step['recovery']['max_retries'] = max_retries - 1
                return True

            elif strategy == 'restart_app':
                # 앱 재시작
                self._restart_nekobox()
                time.sleep(3)
                return True

            return False

        except Exception as e:
            self.logger.error(f"Recovery error: {e}")
            return False

    def _restart_nekobox(self):
        """NekoBox 재시작"""
        try:
            # 종료
            subprocess.run(
                ["adb", "-s", self.device_id, "shell", "am", "force-stop", "moe.nb4a"],
                capture_output=True,
                timeout=5
            )
            time.sleep(1)

            # 실행
            subprocess.run(
                ["adb", "-s", self.device_id, "shell", "am", "start", "-n",
                 "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
                capture_output=True,
                timeout=10
            )

        except Exception as e:
            self.logger.error(f"Restart error: {e}")

    def _capture_screenshot_to_file(self, name: str) -> Optional[str]:
        """스크린샷 캡처 및 파일 저장"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            device_short = self.device_id[-6:] if len(self.device_id) > 6 else self.device_id
            filename = f"{name}_{device_short}_{timestamp}.png"
            filepath = self.debug_dir / filename

            # 디바이스에서 스크린샷
            subprocess.run(
                ["adb", "-s", self.device_id, "shell", "screencap", "-p", "/sdcard/temp_screenshot.png"],
                capture_output=True,
                timeout=10
            )

            # 로컬로 가져오기
            result = subprocess.run(
                ["adb", "-s", self.device_id, "pull", "/sdcard/temp_screenshot.png", str(filepath)],
                capture_output=True,
                timeout=10
            )

            if result.returncode == 0 and filepath.exists():
                return str(filepath)

            return None

        except Exception as e:
            self.logger.debug(f"Screenshot error: {e}")
            return None

    def _save_debug_screenshot(self, name: str):
        """디버그 스크린샷 저장"""
        self._capture_screenshot_to_file(name)

    def load_dataset(self, version: str) -> Optional[Dict]:
        """데이터셋 로드"""
        try:
            dataset_dir = Path("coordinate_datasets")
            dataset_file = dataset_dir / f"{version}.json"

            if not dataset_file.exists():
                self.logger.error(f"Dataset not found: {dataset_file}")
                return None

            with open(dataset_file, 'r', encoding='utf-8') as f:
                dataset = json.load(f)

            self.logger.info(f"Dataset loaded: {dataset_file}")
            return dataset

        except Exception as e:
            self.logger.error(f"Dataset load error: {e}")
            return None


def main():
    """메인 실행 함수 (테스트용)"""
    from adapters.app_logger import AppLogger
    import subprocess

    logger = AppLogger()

    # 디바이스 선택
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    lines = result.stdout.strip().split('\n')[1:]
    device_ids = []

    for line in lines:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            device_ids.append(device_id)

    if not device_ids:
        print("[ERROR] No devices connected")
        return

    print(f"[DEVICES] {len(device_ids)} device(s) found:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"  [{i}] {device_id}")

    device_id = device_ids[0]
    print(f"\n[SELECT] Using: {device_id}")

    # 실행기 생성
    executor = VerifiedCoordinateExecutor(device_id, logger)

    # 데이터셋 로드
    dataset = executor.load_dataset("version_1")
    if not dataset:
        print("[ERROR] Failed to load dataset")
        return

    # 테스트 프로필
    profile = ProxyProfile(
        name="TestProfile",
        proxy_type="socks",
        server="211.254.24.120",
        port=4020,
        username="nicegolf",
        password="1234"
    )

    # 실행
    print("\n[EXECUTE] Starting workflow...")
    success = executor.execute_workflow(dataset, profile)

    if success:
        print("\n[SUCCESS] Workflow completed!")
    else:
        print("\n[FAILED] Workflow failed")


if __name__ == "__main__":
    main()
