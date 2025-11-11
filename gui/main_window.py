"""
PhoneBoard Main GUI Window
메인 윈도우 및 탭 인터페이스
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from gui.device_panel import DevicePanel
from gui.recovery_panel import RecoveryPanel
from gui.logs_panel import LogsPanel
from gui.settings_panel import SettingsPanel
from gui.youtube_login_panel import YouTubeLoginPanel  # 🆕 YouTube Login Panel
from gui.tasks_panel import TasksPanel  # 🆕 Task Management Panel
from gui.controllers import GUIController
from gui.onboarding import show_tutorial
from gui.components.first_run_wizard import show_first_run_wizard  # 🆕 Week 1 Day 5-6
from gui.constants import ACTION_EMOJIS, DEVICE_EMOJIS


class PhoneBoardMainWindow:
    """PhoneBoard 메인 GUI 윈도우"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PhoneBoard Control Panel - 16-Device YouTube Automation")
        self.root.geometry("1200x800")

        # 종료 이벤트 핸들러
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Initialize ToastManager for notifications
        from gui.components.toast import ToastManager
        self.toast = ToastManager(self.root)

        # GUI Controller 초기화
        self.controller = GUIController(self)

        # UI 구성
        self._create_menu_bar()
        self._create_status_bar()
        self._create_main_content()

        # Setup accessibility features (keyboard shortcuts, focus indicators)
        from gui.accessibility import setup_accessibility_features
        self.shortcut_manager = setup_accessibility_features(self.root, self)

        # 초기 데이터 로드
        self.controller.start()

        # 자동 디바이스 스캔
        self.root.after(500, self._initial_scan)

    def _create_menu_bar(self):
        """메뉴바 생성"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 파일 메뉴
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="파일", menu=file_menu)
        file_menu.add_command(label=f"{ACTION_EMOJIS['refresh']} 새로고침", command=self.refresh_all, accelerator="F5")
        file_menu.add_separator()
        file_menu.add_command(label="종료", command=self.on_closing, accelerator="Ctrl+Q")

        # 도구 메뉴
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="도구", menu=tools_menu)
        tools_menu.add_command(label=f"{DEVICE_EMOJIS['device']} 핸드폰 찾기", command=self.scan_devices)
        tools_menu.add_command(label=f"{ACTION_EMOJIS['save']} 로그 저장", command=self.save_logs)
        tools_menu.add_separator()
        tools_menu.add_command(label="초기 설정 마법사", command=lambda: show_first_run_wizard(self.root))  # 🆕 Week 1 Day 5-6
        tools_menu.add_separator()
        tools_menu.add_command(label=f"{ACTION_EMOJIS['settings']} 설정", command=self.show_settings)

        # 도움말 메뉴
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="도움말", menu=help_menu)
        help_menu.add_command(label="튜토리얼 보기", command=self.show_tutorial)
        help_menu.add_separator()
        help_menu.add_command(label="사용 설명서", command=self.show_help)
        help_menu.add_command(label="정보", command=self.show_about)

        # 단축키 바인딩
        self.root.bind("<F5>", lambda e: self.refresh_all())
        self.root.bind("<Control-q>", lambda e: self.on_closing())

    def _create_status_bar(self):
        """하단 상태바 생성"""
        self.status_frame = ttk.Frame(self.root, relief=tk.SUNKEN)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # 상태 레이블들
        self.status_device_label = ttk.Label(
            self.status_frame,
            text="연결된 디바이스: 0/16",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_device_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.status_queue_label = ttk.Label(
            self.status_frame,
            text="대기중인 작업: 0",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_queue_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.status_active_label = ttk.Label(
            self.status_frame,
            text="실행중: 0",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_active_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.status_info_label = ttk.Label(
            self.status_frame,
            text="준비",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_info_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

    def _create_main_content(self):
        """메인 콘텐츠 영역 (탭 인터페이스) 생성"""
        # 탭 노트북 생성
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 탭 1: 디바이스 관리
        self.device_panel = DevicePanel(self.notebook, self.controller)
        self.notebook.add(self.device_panel.frame, text="  디바이스  ")

        # 탭 2: 작업 관리 (🆕 Task Management)
        self.tasks_panel = TasksPanel(self.notebook, self.controller)
        self.notebook.add(self.tasks_panel.frame, text=f"  {ACTION_EMOJIS['task']} 작업 관리  ")

        # 탭 3: YouTube 로그인 (🆕 Natural Google Login with Bot Detection Evasion)
        self.youtube_login_panel = YouTubeLoginPanel(self.notebook, self.controller)
        self.notebook.add(self.youtube_login_panel.frame, text="  🔐 YouTube Login  ")

        # 탭 4: 복구 시스템
        self.recovery_panel = RecoveryPanel(self.notebook, self.controller)
        self.notebook.add(self.recovery_panel.frame, text="  복구 시스템  ")

        # 탭 5: 로그
        self.logs_panel = LogsPanel(self.notebook, self.controller)
        self.notebook.add(self.logs_panel.frame, text="  로그  ")

        # 탭 6: 설정
        self.settings_panel = SettingsPanel(self.notebook, self.controller)
        self.notebook.add(self.settings_panel.frame, text="  설정  ")

    def update_status_bar(self, devices_connected: int, queue_size: int, active_tasks: int, info: str = ""):
        """상태바 업데이트"""
        self.status_device_label.config(text=f"연결된 디바이스: {devices_connected}/16")
        self.status_queue_label.config(text=f"대기중인 작업: {queue_size}")
        self.status_active_label.config(text=f"실행중: {active_tasks}")
        if info:
            self.status_info_label.config(text=info)

    def refresh_all(self):
        """전체 새로고침"""
        self.controller.refresh_devices()
        self.device_panel.refresh()
        self.logs_panel.add_log("INFO", "전체 새로고침 완료")

    def scan_devices(self):
        """핸드폰 검색 (ADB 디바이스 스캔)"""
        self.controller.scan_devices()
        self.device_panel.refresh()

    def save_logs(self):
        """로그 저장"""
        self.logs_panel.save_logs()

    def show_settings(self):
        """설정 패널로 이동"""
        self.notebook.select(self.settings_panel.frame)

    def show_help(self):
        """도움말 표시"""
        help_text = """
PhoneBoard Control Panel 사용 설명서

1. 디바이스 탭
   - 연결된 16대의 Android 디바이스 상태 확인
   - 디바이스 선택 및 개별 제어
   - IP 주소 및 YouTube 상태 모니터링

2. 복구 시스템 탭
   - Google 계정 차단 복구
   - YouTube 데이터 초기화
   - 인터넷 우회 IP 변경
   - 5단계 fallback 복구 시스템

3. 로그 탭
   - 실시간 로그 모니터링
   - 레벨별 필터링 (INFO/WARNING/CRITICAL)
   - 로그 저장 및 검색

4. 설정 탭
   - 복구 시스템 설정
   - 알림 설정
   - 작업 설정

단축키:
- F5: 전체 새로고침
- Ctrl+Q: 종료
        """
        messagebox.showinfo("도움말", help_text)

    def show_about(self):
        """정보 표시"""
        about_text = """
PhoneBoard Control Panel v1.0.0

16-Device YouTube Automation System

Samsung Galaxy S8 (SM-G9550) x 16
Android 9

개발: PhoneBoard Team
2025
        """
        messagebox.showinfo("정보", about_text)

    def _initial_scan(self):
        """시작 시 자동 핸드폰 찾기"""
        # 🆕 Week 1 Day 5-6: Show first-run wizard if not completed
        # This will check if wizard was already run and only show if needed
        self.root.after(100, lambda: show_first_run_wizard(self.root))

        self.status_info_label.config(text="핸드폰 찾는 중...")
        self.scan_devices()
        self.status_info_label.config(text="준비 완료")

        # 중계 서버 부족 경고 체크
        self.root.after(1000, self._check_proxy_shortage)

        # 첫 실행 시 튜토리얼 자동 표시
        if not self.controller.get_setting("tutorial_completed", False):
            # 0.5초 후에 튜토리얼 표시 (UI 초기화 완료 대기)
            self.root.after(500, self.show_tutorial)

    def show_tutorial(self):
        """튜토리얼 표시"""
        def on_tutorial_complete(dont_show_again):
            if dont_show_again:
                self.controller.save_setting("tutorial_completed", True)

        show_tutorial(self.root, on_tutorial_complete)

    def _check_proxy_shortage(self):
        """중계 서버 부족 경고 체크"""
        # 중계 서버 풀 상태 가져오기
        proxy_status = self.controller.proxy_pool.get_pool_status()
        total_proxies = proxy_status["total"]

        # 연결된 디바이스 수
        connected_devices = len(self.controller.devices)

        # VPN이 활성화되어 있고, 중계 서버가 부족한 경우
        if self.controller.vpn_enabled and total_proxies < connected_devices:
            shortage = connected_devices - total_proxies

            warning_msg = f"""
⚠️ 중계 서버 부족 경고

현재 연결된 디바이스: {connected_devices}개
사용 가능한 중계 서버: {total_proxies}개
부족한 중계 서버: {shortage}개

{shortage}개 디바이스에 중계 서버가 할당되지 않습니다.
ip.txt 파일에 {shortage}개 이상의 중계 서버를 추가해주세요.

현재 상태:
- 할당됨: {proxy_status["assigned"]}개
- 사용 가능: {proxy_status["available"]}개
- 활용률: {proxy_status["utilization"]}
            """

            messagebox.showwarning("중계 서버 부족", warning_msg)

    def on_closing(self):
        """종료 이벤트 핸들러"""
        if messagebox.askokcancel("종료", "PhoneBoard를 종료하시겠습니까?"):
            self.controller.stop()
            self.root.destroy()

    def run(self):
        """GUI 실행"""
        self.root.mainloop()


def main():
    """메인 함수"""
    app = PhoneBoardMainWindow()
    app.run()


if __name__ == "__main__":
    main()