"""
Onboarding Tutorial Wizard
첫 실행 튜토리얼 - 5단계 마법사
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional


class OnboardingWizard:
    """온보딩 튜토리얼 마법사"""

    def __init__(self, parent, on_complete: Optional[Callable] = None):
        """
        Args:
            parent: 부모 윈도우
            on_complete: 튜토리얼 완료 시 호출될 콜백 함수 (bool: 다시_보지_않기)
        """
        self.parent = parent
        self.on_complete_callback = on_complete

        # 현재 단계
        self.current_step = 0
        self.total_steps = 5

        # 다시 보지 않기 옵션
        self.dont_show_again = tk.BooleanVar(value=False)

        # 튜토리얼 윈도우 생성
        self.wizard = tk.Toplevel(parent)
        self.wizard.title("PhoneBoard 사용 가이드")
        self.wizard.geometry("700x500")
        self.wizard.resizable(False, False)
        self.wizard.transient(parent)
        self.wizard.grab_set()

        # 창 중앙 배치
        self.wizard.update_idletasks()
        x = (self.wizard.winfo_screenwidth() // 2) - (700 // 2)
        y = (self.wizard.winfo_screenheight() // 2) - (500 // 2)
        self.wizard.geometry(f"700x500+{x}+{y}")

        self._create_ui()
        self._show_step(0)

    def _create_ui(self):
        """UI 구성"""
        # 헤더
        header_frame = ttk.Frame(self.wizard, relief=tk.RAISED, borderwidth=1)
        header_frame.pack(fill=tk.X, padx=0, pady=0)

        ttk.Label(
            header_frame,
            text="PhoneBoard 사용 가이드",
            font=("Arial", 16, "bold"),
            foreground="#1976D2"
        ).pack(pady=15)

        # 진행 단계 표시
        self.progress_label = ttk.Label(
            header_frame,
            text="1 / 5",
            font=("Arial", 10)
        )
        self.progress_label.pack(pady=(0, 10))

        # 메인 콘텐츠 영역
        self.content_frame = ttk.Frame(self.wizard)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # 하단 버튼 영역
        button_frame = ttk.Frame(self.wizard)
        button_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        # 다시 보지 않기 체크박스
        self.dont_show_checkbox = ttk.Checkbutton(
            button_frame,
            text="다시 보지 않기",
            variable=self.dont_show_again
        )
        self.dont_show_checkbox.pack(side=tk.LEFT)

        # 버튼들
        self.skip_button = ttk.Button(
            button_frame,
            text="건너뛰기",
            command=self.skip_tutorial
        )
        self.skip_button.pack(side=tk.RIGHT, padx=5)

        self.next_button = ttk.Button(
            button_frame,
            text="다음",
            command=self.next_step,
            width=10
        )
        self.next_button.pack(side=tk.RIGHT, padx=5)

        self.prev_button = ttk.Button(
            button_frame,
            text="이전",
            command=self.prev_step,
            width=10,
            state=tk.DISABLED
        )
        self.prev_button.pack(side=tk.RIGHT, padx=5)

    def _show_step(self, step: int):
        """특정 단계 표시"""
        # 기존 콘텐츠 삭제
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # 진행 상태 업데이트
        self.progress_label.config(text=f"{step + 1} / {self.total_steps}")

        # 단계별 콘텐츠 표시
        if step == 0:
            self._show_welcome()
        elif step == 1:
            self._show_device_connection()
        elif step == 2:
            self._show_device_selection()
        elif step == 3:
            self._show_recovery_system()
        elif step == 4:
            self._show_monitoring()

        # 버튼 상태 업데이트
        self.prev_button.config(state=tk.NORMAL if step > 0 else tk.DISABLED)

        if step == self.total_steps - 1:
            self.next_button.config(text="완료", command=self.finish_tutorial)
        else:
            self.next_button.config(text="다음", command=self.next_step)

    def _show_welcome(self):
        """1단계: 환영 및 소개"""
        ttk.Label(
            self.content_frame,
            text="PhoneBoard에 오신 것을 환영합니다! 🎉",
            font=("Arial", 14, "bold")
        ).pack(pady=20)

        intro_text = """
PhoneBoard는 최대 16대의 Android 디바이스를 동시에 관리하고
YouTube 자동화 작업을 수행하는 강력한 도구입니다.

주요 기능:
• 다중 디바이스 모니터링 및 제어
• Google 계정 차단 자동 복구
• YouTube 앱 자동화 (댓글, 답글 등)
• VPN/프록시 관리
• 실시간 로그 및 상태 추적

이 가이드에서는 PhoneBoard의 기본 사용법을
5단계에 걸쳐 안내해드립니다.
        """

        text_widget = tk.Text(
            self.content_frame,
            wrap=tk.WORD,
            height=15,
            font=("Arial", 11),
            relief=tk.FLAT,
            background="#F5F5F5",
            padx=20,
            pady=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True, pady=10)
        text_widget.insert("1.0", intro_text.strip())
        text_widget.config(state=tk.DISABLED)

    def _show_device_connection(self):
        """2단계: 디바이스 연결 확인"""
        ttk.Label(
            self.content_frame,
            text="디바이스 연결 확인하기",
            font=("Arial", 14, "bold")
        ).pack(pady=20)

        guide_text = """
1. USB 케이블로 Android 디바이스를 PC에 연결합니다

2. 각 디바이스에서 "개발자 옵션"을 활성화합니다:
   - 설정 > 휴대전화 정보 > 빌드 번호를 7번 탭
   - 설정 > 개발자 옵션 > USB 디버깅 활성화

3. PhoneBoard가 자동으로 연결된 디바이스를 스캔합니다
   - 메인 화면 상단의 "연결된 디바이스: X/16" 확인
   - 수동 스캔: 파일 > 새로고침 (F5)

4. 디바이스 탭에서 연결된 디바이스 목록을 확인할 수 있습니다

💡 팁: 디바이스가 인식되지 않으면 USB 케이블을 다시 연결하거나
ADB 드라이버를 설치했는지 확인하세요.
        """

        text_widget = tk.Text(
            self.content_frame,
            wrap=tk.WORD,
            height=15,
            font=("Arial", 10),
            relief=tk.FLAT,
            background="#F5F5F5",
            padx=20,
            pady=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True, pady=10)
        text_widget.insert("1.0", guide_text.strip())
        text_widget.config(state=tk.DISABLED)

    def _show_device_selection(self):
        """3단계: 디바이스 선택 방법"""
        ttk.Label(
            self.content_frame,
            text="디바이스 선택하기",
            font=("Arial", 14, "bold")
        ).pack(pady=20)

        guide_text = """
디바이스 탭에서 작업할 디바이스를 선택하는 방법:

1. 개별 선택:
   - 디바이스 목록에서 원하는 디바이스 행을 클릭
   - 체크박스 [v] 표시 확인

2. 전체 선택:
   - "전체 선택" 버튼 클릭
   - 모든 디바이스에 체크 표시

3. 선택 해제:
   - "선택 해제" 버튼으로 모든 선택 취소
   - 또는 개별 디바이스를 다시 클릭

4. 상태 색상으로 구분:
   🟢 정상: YouTube 설치됨, 작업 준비 완료
   🔵 작업중: 현재 작업 실행 중
   🔴 오류: 문제 발생, 확인 필요
   🟡 주의: YouTube 미설치 등 조치 필요
   ⚪ 대기: 유휴 상태

💡 팁: 여러 디바이스를 선택한 후 "빠른 작업" 버튼으로
일괄 작업을 수행할 수 있습니다.
        """

        text_widget = tk.Text(
            self.content_frame,
            wrap=tk.WORD,
            height=15,
            font=("Arial", 10),
            relief=tk.FLAT,
            background="#F5F5F5",
            padx=20,
            pady=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True, pady=10)
        text_widget.insert("1.0", guide_text.strip())
        text_widget.config(state=tk.DISABLED)

    def _show_recovery_system(self):
        """4단계: 복구 시스템 사용법"""
        ttk.Label(
            self.content_frame,
            text="복구 시스템 사용하기",
            font=("Arial", 14, "bold")
        ).pack(pady=20)

        guide_text = """
Google 계정 차단 시 자동 복구 방법:

1. 복구 탭으로 이동

2. 복구 레벨 선택:
   • Level 2 (스마트 자동 복구) - 권장
     화면 요소를 자동으로 찾아 처리, 가장 안정적

   • Level 3 (빠른 복구)
     미리 정해진 위치를 클릭, 빠르지만 UI 변경에 취약

   • Level 4 (반자동 복구)
     IP 변경은 수동, 나머지는 자동, 100% 성공률

3. 디바이스 탭에서 복구할 디바이스 선택

4. "복구 시작" 버튼 클릭

5. 진행 상황 모니터링:
   - 각 디바이스별 진행률 바 표시
   - 완료 시 토스트 알림

💡 팁:
- 처음에는 Level 2로 시도해보세요
- 실패하면 더 높은 레벨로 재시도
- Level 4는 가장 확실하지만 수동 조작이 필요합니다
        """

        text_widget = tk.Text(
            self.content_frame,
            wrap=tk.WORD,
            height=15,
            font=("Arial", 10),
            relief=tk.FLAT,
            background="#F5F5F5",
            padx=20,
            pady=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True, pady=10)
        text_widget.insert("1.0", guide_text.strip())
        text_widget.config(state=tk.DISABLED)

    def _show_monitoring(self):
        """5단계: 로그 및 상태 모니터링"""
        ttk.Label(
            self.content_frame,
            text="로그 및 상태 확인하기",
            font=("Arial", 14, "bold")
        ).pack(pady=20)

        guide_text = """
실시간 로그와 시스템 상태를 모니터링하는 방법:

1. 로그 탭:
   • 모든 작업 로그를 실시간으로 확인
   • 색상별 로그 레벨:
     - 초록: 정보 (INFO)
     - 노랑: 경고 (WARNING)
     - 빨강: 오류 (ERROR)
     - 진한 빨강: 치명적 오류 (CRITICAL)

   • 로그 필터: 레벨별로 필터링 가능
   • 로그 저장: 파일로 저장하여 나중에 분석

2. 상태바 (화면 하단):
   • 연결된 디바이스 수
   • 대기 중인 작업 수
   • 실행 중인 작업 수
   • 현재 상태 메시지

3. 토스트 알림 (우하단):
   • 작업 시작/완료 시 자동 알림
   • 3초 후 자동으로 사라짐
   • 색상으로 상태 구분

💡 팁:
- 로그는 문제 해결의 핵심입니다
- 오류 발생 시 로그를 확인하면 원인을 파악할 수 있습니다
- 로그를 저장해두면 나중에 패턴 분석이 가능합니다

축하합니다! 이제 PhoneBoard를 사용할 준비가 되었습니다. 🎉
        """

        text_widget = tk.Text(
            self.content_frame,
            wrap=tk.WORD,
            height=15,
            font=("Arial", 10),
            relief=tk.FLAT,
            background="#F5F5F5",
            padx=20,
            pady=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True, pady=10)
        text_widget.insert("1.0", guide_text.strip())
        text_widget.config(state=tk.DISABLED)

    def next_step(self):
        """다음 단계로 이동"""
        if self.current_step < self.total_steps - 1:
            self.current_step += 1
            self._show_step(self.current_step)

    def prev_step(self):
        """이전 단계로 이동"""
        if self.current_step > 0:
            self.current_step -= 1
            self._show_step(self.current_step)

    def skip_tutorial(self):
        """튜토리얼 건너뛰기"""
        self.wizard.destroy()
        if self.on_complete_callback:
            self.on_complete_callback(self.dont_show_again.get())

    def finish_tutorial(self):
        """튜토리얼 완료"""
        self.wizard.destroy()
        if self.on_complete_callback:
            self.on_complete_callback(self.dont_show_again.get())


def show_tutorial(parent, on_complete: Optional[Callable] = None):
    """
    튜토리얼 표시 헬퍼 함수

    Args:
        parent: 부모 윈도우
        on_complete: 완료 시 콜백 (bool: 다시_보지_않기)
    """
    OnboardingWizard(parent, on_complete)
