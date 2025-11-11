"""
NekoBox UI 덤프 수집 유틸리티
모든 연결된 디바이스에서 NekoBox UI 구조를 덤프하여 버전 차이를 분석
"""

import subprocess
import time
import sys
from pathlib import Path
from datetime import datetime

# src 디렉토리 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger


class NekoBoxUIDumpCollector:
    """NekoBox UI 덤프 수집기"""

    def __init__(self):
        self.logger = AppLogger()
        self.package_name = "moe.nb4a"
        self.main_activity = "io.nekohasekai.sagernet.ui.MainActivity"
        self.dump_dir = Path("ui_dumps/device_dumps")
        self.dump_dir.mkdir(parents=True, exist_ok=True)

    def get_connected_devices(self):
        """연결된 디바이스 목록 조회"""
        try:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )

            devices = []
            lines = result.stdout.strip().split('\n')[1:]

            for line in lines:
                if '\tdevice' in line:
                    device_id = line.split('\t')[0]
                    devices.append(device_id)

            return devices

        except Exception as e:
            self.logger.error(f"디바이스 목록 조회 실패: {e}")
            return []

    def launch_nekobox(self, device_id: str) -> bool:
        """NekoBox 앱 실행"""
        try:
            cmd = [
                "adb", "-s", device_id, "shell", "am", "start", "-n",
                f"{self.package_name}/{self.main_activity}"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                self.logger.info(f"[OK] {device_id} NekoBox 실행")
                return True
            else:
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패: {result.stderr}")
                return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} NekoBox 실행 예외: {e}")
            return False

    def dump_ui_hierarchy(self, device_id: str) -> str:
        """UI 계층 구조 덤프"""
        try:
            # 기존 덤프 파일 삭제
            subprocess.run(
                ["adb", "-s", device_id, "shell", "rm", "-f", "/sdcard/window_dump.xml"],
                capture_output=True,
                timeout=5
            )

            # UI 덤프 생성
            result = subprocess.run(
                ["adb", "-s", device_id, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
                capture_output=True,
                text=True,
                timeout=15
            )

            if result.returncode != 0:
                self.logger.error(f"[ERROR] {device_id} UI 덤프 실패: {result.stderr}")
                return ""

            # 덤프 파일 가져오기
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            device_short = device_id[-6:] if len(device_id) > 6 else device_id
            local_file = self.dump_dir / f"nekobox_main_{device_short}_{timestamp}.xml"

            result = subprocess.run(
                ["adb", "-s", device_id, "pull", "/sdcard/window_dump.xml", str(local_file)],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and local_file.exists():
                self.logger.info(f"[OK] {device_id} UI 덤프 저장: {local_file.name}")
                return str(local_file)
            else:
                self.logger.error(f"[ERROR] {device_id} 덤프 파일 가져오기 실패")
                return ""

        except subprocess.TimeoutExpired:
            self.logger.error(f"[ERROR] {device_id} UI 덤프 타임아웃")
            return ""
        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} UI 덤프 예외: {e}")
            return ""

    def collect_from_device(self, device_id: str) -> bool:
        """단일 디바이스에서 UI 덤프 수집"""
        try:
            self.logger.info(f"\n{'='*60}")
            self.logger.info(f"디바이스: {device_id}")
            self.logger.info(f"{'='*60}")

            # NekoBox 실행
            if not self.launch_nekobox(device_id):
                return False

            # UI 로딩 대기
            self.logger.info(f"[WAIT] UI 로딩 대기 (3초)...")
            time.sleep(3)

            # 메인 화면 덤프
            dump_file = self.dump_ui_hierarchy(device_id)
            if not dump_file:
                return False

            # 스크린샷도 함께 저장
            screenshot_file = dump_file.replace('.xml', '.png')
            subprocess.run(
                ["adb", "-s", device_id, "shell", "screencap", "-p", "/sdcard/screenshot.png"],
                capture_output=True,
                timeout=10
            )
            subprocess.run(
                ["adb", "-s", device_id, "pull", "/sdcard/screenshot.png", screenshot_file],
                capture_output=True,
                timeout=10
            )

            self.logger.info(f"[OK] {device_id} 수집 완료!")
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 수집 실패: {e}")
            return False

    def collect_all(self):
        """모든 연결된 디바이스에서 UI 덤프 수집"""
        devices = self.get_connected_devices()

        if not devices:
            self.logger.error("연결된 디바이스가 없습니다!")
            return

        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"총 {len(devices)}대 디바이스 발견")
        self.logger.info(f"{'='*60}\n")

        success_count = 0
        failed_devices = []

        for i, device_id in enumerate(devices, 1):
            self.logger.info(f"\n[{i}/{len(devices)}] 처리 중: {device_id}")

            if self.collect_from_device(device_id):
                success_count += 1
            else:
                failed_devices.append(device_id)

            # 다음 디바이스로 넘어가기 전 대기
            if i < len(devices):
                time.sleep(2)

        # 결과 요약
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"수집 완료 요약")
        self.logger.info(f"{'='*60}")
        self.logger.info(f"성공: {success_count}/{len(devices)}")

        if failed_devices:
            self.logger.info(f"실패 디바이스:")
            for device_id in failed_devices:
                self.logger.info(f"  - {device_id}")

        self.logger.info(f"\n덤프 파일 저장 위치: {self.dump_dir}")


def main():
    """메인 실행 함수"""
    print("=" * 80)
    print("NekoBox UI 덤프 수집 유틸리티")
    print("=" * 80)

    collector = NekoBoxUIDumpCollector()
    collector.collect_all()

    print("\n" + "=" * 80)
    print("수집 완료! 다음 단계:")
    print("1. ui_dumps/device_dumps/ 디렉토리의 XML 파일들을 확인")
    print("2. analyze_ui_versions.py 스크립트로 버전 차이 분석")
    print("=" * 80)


if __name__ == "__main__":
    main()