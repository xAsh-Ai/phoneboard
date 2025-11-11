"""
알림 시스템 - 최악의 시나리오 대비
"""

import subprocess
import time
from enum import Enum
from typing import Optional
from adapters.app_logger import AppLogger


class AlertLevel(Enum):
    """알림 수준"""
    INFO = "정보"
    WARNING = "경고"
    CRITICAL = "긴급"


class NotificationSystem:
    """다층 알림 시스템"""

    def __init__(self):
        self.logger = AppLogger()

    def notify(self, level: AlertLevel, message: str, device_id: Optional[str] = None):
        """통합 알림"""

        full_message = f"[{level.value}] {message}"
        if device_id:
            full_message += f" (디바이스: {device_id[:16]})"

        # 1. 로그 기록
        if level == AlertLevel.INFO:
            self.logger.info(full_message)
        elif level == AlertLevel.WARNING:
            self.logger.warning(full_message)
        elif level == AlertLevel.CRITICAL:
            self.logger.error(full_message)

        # 2. 콘솔 알림 (색상)
        self._console_alert(level, full_message)

        # 3. 시스템 알림음
        if level in [AlertLevel.WARNING, AlertLevel.CRITICAL]:
            self._play_alert_sound(level)

        # 4. 텔레그램 알림 (설정되어 있으면)
        if level == AlertLevel.CRITICAL:
            self._send_telegram(full_message)

        # 5. 카카오톡 알림 (설정되어 있으면)
        if level == AlertLevel.CRITICAL:
            self._send_kakaotalk(full_message)

        # 6. 로그 파일 저장
        self._save_to_alert_log(level, full_message)

    def _console_alert(self, level: AlertLevel, message: str):
        """콘솔 알림"""
        colors = {
            AlertLevel.INFO: "",
            AlertLevel.WARNING: "[WARNING] ",
            AlertLevel.CRITICAL: "[!!!CRITICAL!!!] "
        }

        print(f"\n{'=' * 80}")
        print(f"{colors[level]}{message}")
        print(f"{'=' * 80}\n")

    def _play_alert_sound(self, level: AlertLevel):
        """시스템 알림음 재생"""
        try:
            if level == AlertLevel.WARNING:
                # Windows 경고음
                import winsound
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            elif level == AlertLevel.CRITICAL:
                # Windows 오류음 (3회)
                import winsound
                for _ in range(3):
                    winsound.MessageBeep(winsound.MB_ICONHAND)
                    time.sleep(0.5)
        except Exception as e:
            self.logger.debug(f"알림음 재생 실패: {e}")

    def _send_telegram(self, message: str):
        """텔레그램 알림 (선택적)"""
        # TODO: 텔레그램 설정 시 구현
        pass

    def _send_kakaotalk(self, message: str):
        """카카오톡 알림 (선택적)"""
        # TODO: 카카오톡 설정 시 구현
        pass

    def _save_to_alert_log(self, level: AlertLevel, message: str):
        """알림 로그 저장"""
        import datetime

        log_file = "alerts.log"
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {level.value} - {message}\n")


class ManualInterventionGuide:
    """수동 개입 가이드"""

    def __init__(self):
        self.notifier = NotificationSystem()

    def request_manual_nekobox_switch(self, device_id: str, target_profile: str):
        """NekoBox 수동 전환 요청"""

        message = f"""
┌─────────────────────────────────────────────────────────┐
│               🚨 수동 개입 필요 🚨                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  디바이스: {device_id[:16]}                             │
│  작업: NekoBox 프로필 전환                              │
│                                                         │
│  📱 진행 방법:                                          │
│  1. 디바이스에서 NekoBox 앱 실행                        │
│  2. 프로필 목록에서 '{target_profile}' 선택             │
│  3. VPN 연결 확인 (초록색)                              │
│  4. 이 스크립트 창에서 Enter 키 입력                    │
│                                                         │
└─────────────────────────────────────────────────────────┘
        """

        self.notifier.notify(AlertLevel.WARNING, message, device_id)

        # 사용자 확인 대기
        input("\n[대기 중] 위 작업 완료 후 Enter를 눌러주세요...")

    def request_new_ip_pool(self, failed_ips: list):
        """새 IP 풀 요청"""

        message = f"""
┌─────────────────────────────────────────────────────────┐
│          🆘 모든 IP 차단됨 - 새 IP 필요 🆘             │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  차단된 IP 목록:                                        │
│  {', '.join(failed_ips[:5])}...                         │
│                                                         │
│  📋 필요한 조치:                                        │
│  1. 프록시 공급업체에 연락                              │
│  2. 새로운 IP 목록 확보                                 │
│  3. config/proxy_pool.json 파일 업데이트               │
│  4. 스크립트 재실행                                     │
│                                                         │
│  ⚠️ 작업이 일시 중단되었습니다                          │
│                                                         │
└─────────────────────────────────────────────────────────┘
        """

        self.notifier.notify(AlertLevel.CRITICAL, message)

    def show_partial_failure_report(self, success_devices: list, failed_devices: list):
        """부분 실패 보고서"""

        total = len(success_devices) + len(failed_devices)
        success_rate = len(success_devices) / total * 100 if total > 0 else 0

        message = f"""
┌─────────────────────────────────────────────────────────┐
│                 📊 복구 결과 요약                       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  전체: {total}대                                        │
│  성공: {len(success_devices)}대 ({success_rate:.1f}%)  │
│  실패: {len(failed_devices)}대                          │
│                                                         │
│  ✅ 성공한 디바이스:                                    │
│  {', '.join([d[:8] for d in success_devices[:5]])}...  │
│                                                         │
│  ❌ 실패한 디바이스:                                    │
│  {', '.join([d[:8] for d in failed_devices[:5]])}...   │
│                                                         │
│  📋 다음 단계:                                          │
│  1. 실패한 디바이스 재시도? (y/n)                      │
│  2. 수동 복구 필요한 것만 처리? (y/n)                  │
│                                                         │
└─────────────────────────────────────────────────────────┘
        """

        self.notifier.notify(AlertLevel.WARNING, message)

        choice = input("\n선택하세요 (1=재시도, 2=수동처리, n=건너뛰기): ").strip().lower()
        return choice


def test_notification_system():
    """알림 시스템 테스트"""

    notifier = NotificationSystem()
    guide = ManualInterventionGuide()

    print("\n[TEST 1] INFO 알림")
    notifier.notify(AlertLevel.INFO, "디바이스 복구 시작", "988919484344525849")
    time.sleep(1)

    print("\n[TEST 2] WARNING 알림")
    notifier.notify(AlertLevel.WARNING, "VPN 연결 재시도 중", "988919484344525849")
    time.sleep(1)

    print("\n[TEST 3] CRITICAL 알림")
    notifier.notify(AlertLevel.CRITICAL, "모든 복구 방법 실패", "988919484344525849")
    time.sleep(1)

    print("\n[TEST 4] 수동 개입 가이드")
    # guide.request_manual_nekobox_switch("988919484344525849", "Profile_5")

    print("\n[TEST 5] 부분 실패 보고서")
    # guide.show_partial_failure_report(
    #     success_devices=["988919484344525849", "98891a424446354950"],
    #     failed_devices=["988954364953444545", "98895a375353353938"]
    # )


if __name__ == "__main__":
    test_notification_system()
