"""
Recovery System Panel
Google 계정 차단 복구 및 YouTube 초기화 제어
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Dict
from gui.dialogs import show_toast
from gui.constants import (
    RECOVERY_LEVEL_STYLES, get_recovery_level_style,
    STATUS_COLORS, TEXT_COLORS, BG_COLORS, get_button_style
)
from gui.components.colored_widgets import ColoredButton, create_progress_bar


class RecoveryPanel:
    """복구 시스템 패널"""

    def __init__(self, parent, controller):
        self.parent = parent
        self.controller = controller
        self.frame = ttk.Frame(parent)

        # 복구 진행 상태
        self.recovery_in_progress = False
        self.recovery_devices = {}  # {device_id: {"status": str, "progress": int}}

        # 🆕 Subscribe to event bus for automatic updates
        controller.event_bus.subscribe('recovery_started', self._on_recovery_started)
        controller.event_bus.subscribe('recovery_progress', self._on_recovery_progress)
        controller.event_bus.subscribe('recovery_completed', self._on_recovery_completed)
        controller.event_bus.subscribe('recovery_failed', self._on_recovery_failed)
        controller.event_bus.subscribe('device_selected', self._on_device_selected)

        self._create_ui()

    def _create_ui(self):
        """UI 생성"""
        # 상단: 복구 레벨 선택
        self._create_level_selection()

        # 중간: 대상 디바이스 및 제어
        self._create_control_section()

        # 하단: 진행 상황
        self._create_progress_section()

    def _create_level_selection(self):
        """복구 방법 선택 섹션"""
        level_frame = ttk.LabelFrame(self.frame, text="복구 방법 선택", padding=10)
        level_frame.pack(fill=tk.X, padx=10, pady=5)

        # 복구 방법 라디오 버튼
        self.recovery_level_var = tk.IntVar(value=2)

        # 방법 1: 설정 파일 (미구현)
        style1 = get_recovery_level_style(1)
        level1_radio = ttk.Radiobutton(
            level_frame,
            text=f"{style1['emoji']} {style1['name']}: {style1['description']}",
            variable=self.recovery_level_var,
            value=1,
            state=tk.DISABLED
        )
        level1_radio.grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Label(
            level_frame,
            text=f"인터넷 우회 설정 파일 직접 수정 ({style1['status']})",
            foreground=TEXT_COLORS["secondary"]
        ).grid(row=0, column=1, sticky=tk.W, padx=20)

        # 방법 2: 자동 클릭 방식 (권장)
        style2 = get_recovery_level_style(2)
        level2_radio = ttk.Radiobutton(
            level_frame,
            text=f"{style2['emoji']} {style2['name']}: {style2['description']}",
            variable=self.recovery_level_var,
            value=2
        )
        level2_radio.grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Label(
            level_frame,
            text=f"화면 요소를 자동으로 찾아서 처리 ({style2['status']})",
            foreground=TEXT_COLORS["info"]
        ).grid(row=1, column=1, sticky=tk.W, padx=20)

        # 방법 3: 빠른 클릭 방식
        style3 = get_recovery_level_style(3)
        level3_radio = ttk.Radiobutton(
            level_frame,
            text=f"{style3['emoji']} {style3['name']}: {style3['description']}",
            variable=self.recovery_level_var,
            value=3
        )
        level3_radio.grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Label(
            level_frame,
            text=f"미리 정해진 위치를 바로 클릭 ({style3['status']})",
            foreground=TEXT_COLORS["warning"]
        ).grid(row=2, column=1, sticky=tk.W, padx=20)

        # 방법 4: 반자동 방식 (안전)
        style4 = get_recovery_level_style(4)
        level4_radio = ttk.Radiobutton(
            level_frame,
            text=f"{style4['emoji']} {style4['name']}: {style4['description']}",
            variable=self.recovery_level_var,
            value=4
        )
        level4_radio.grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Label(
            level_frame,
            text=f"IP 변경만 사용자가 직접, 나머지는 자동 처리 ({style4['status']})",
            foreground=TEXT_COLORS["success"]
        ).grid(row=3, column=1, sticky=tk.W, padx=20)

        # 방법 5: 수동 처리 (긴급)
        style5 = get_recovery_level_style(5)
        level5_label = ttk.Label(
            level_frame,
            text=f"{style5['emoji']} {style5['name']}: {style5['description']}",
            foreground=TEXT_COLORS["error"]
        )
        level5_label.grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Label(
            level_frame,
            text=f"모든 복구 실패 시 자동 진입 ({style5['status']})",
            foreground="gray"
        ).grid(row=4, column=1, sticky=tk.W, padx=20)

    def _create_control_section(self):
        """제어 섹션"""
        control_frame = ttk.LabelFrame(self.frame, text="복구 제어", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        # 대상 디바이스 표시
        device_info_frame = ttk.Frame(control_frame)
        device_info_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(device_info_frame, text="대상 디바이스:").pack(side=tk.LEFT)
        self.target_devices_label = ttk.Label(
            device_info_frame,
            text="선택된 디바이스: 0대",
            font=("Arial", 10, "bold")
        )
        self.target_devices_label.pack(side=tk.LEFT, padx=10)

        # 버튼
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X)

        self.start_button = ColoredButton(
            button_frame,
            text="복구 시작",
            command=self.start_recovery,
            button_type="success",
            width=15,
            tooltip="Start recovery process for selected devices using chosen recovery level"
        )
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = ColoredButton(
            button_frame,
            text="중지",
            command=self.stop_recovery,
            button_type="danger",
            state=tk.DISABLED,
            width=15,
            tooltip="Stop ongoing recovery process"
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text="YouTube만 초기화",
            command=self.quick_reset_youtube,
            button_type="secondary",
            width=15,
            tooltip="Quick reset YouTube app only (clear data and cache)"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text="🌐 인터넷 우회 IP 변경",
            command=self.change_ip_only,
            button_type="primary",
            width=18,
            tooltip="Change VPN IP address for internet bypass (NekoBox profile switch)"
        ).pack(side=tk.LEFT, padx=5)

    def _create_progress_section(self):
        """진행 상황 섹션"""
        progress_frame = ttk.LabelFrame(self.frame, text="진행 상황", padding=10)
        progress_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 스크롤 가능한 진행률 영역
        canvas_frame = ttk.Frame(progress_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        # 캔버스 + 스크롤바
        self.progress_canvas = tk.Canvas(canvas_frame, bg="white")
        scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.progress_canvas.yview)
        self.scrollable_frame = ttk.Frame(self.progress_canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.progress_canvas.configure(scrollregion=self.progress_canvas.bbox("all"))
        )

        self.progress_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.progress_canvas.configure(yscrollcommand=scrollbar.set)

        self.progress_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 초기 메시지
        self.no_progress_label = ttk.Label(
            self.scrollable_frame,
            text="복구를 시작하려면 '복구 시작' 버튼을 클릭하세요.",
            foreground="gray"
        )
        self.no_progress_label.pack(pady=20)

    def start_recovery(self):
        """복구 시작"""
        # 디바이스 패널에서 선택된 디바이스 가져오기
        selected_devices = self.controller.get_selected_devices()

        if not selected_devices:
            messagebox.showwarning(
                "디바이스를 선택하세요",
                "복구할 디바이스를 먼저 선택해 주세요.\n\n디바이스 탭에서 디바이스를 선택한 후 다시 시도하세요."
            )
            return

        # 복구 방법 확인
        level = self.recovery_level_var.get()

        # 방법별 설명
        level_names = {
            2: "자동 클릭 방식",
            3: "빠른 클릭 방식",
            4: "반자동 방식 (IP는 수동)"
        }

        # 확인 다이얼로그
        confirm_msg = f"""
선택된 디바이스: {len(selected_devices)}대
복구 방법: {level_names.get(level, f"방법 {level}")}

복구를 시작하시겠습니까?

소요 시간: 약 2-5분 (디바이스당)
        """

        if not messagebox.askyesno("복구 시작", confirm_msg):
            return

        # UI 상태 변경
        self.recovery_in_progress = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)

        # 진행 상황 초기화
        self._init_progress_bars(selected_devices)

        # 토스트 알림
        show_toast(
            self.parent,
            f"{len(selected_devices)}대 디바이스 복구 시작",
            notification_type="info"
        )

        # 컨트롤러에 복구 요청
        self.controller.start_recovery_async(selected_devices, level, self.on_recovery_update)

    def stop_recovery(self):
        """복구 중지"""
        if messagebox.askyesno("확인", "복구를 중지하시겠습니까?"):
            self.controller.stop_recovery()
            self._reset_ui()

    def quick_reset_youtube(self):
        """YouTube만 빠르게 초기화"""
        selected_devices = self.controller.get_selected_devices()

        if not selected_devices:
            messagebox.showwarning(
                "디바이스를 선택하세요",
                "초기화할 디바이스를 먼저 선택해 주세요.\n\n디바이스 탭에서 디바이스를 선택한 후 다시 시도하세요."
            )
            return

        confirm_msg = f"""
선택된 디바이스: {len(selected_devices)}대

YouTube 앱 데이터를 초기화하시겠습니까?

효과:
- 로그인 정보 삭제
- 시청 기록 삭제
- 앱 설정 초기화

소요 시간: 약 5-10초
        """

        if messagebox.askyesno("YouTube 초기화", confirm_msg):
            show_toast(self.parent, "YouTube 초기화 중...", notification_type="info")
            self.controller.quick_reset_youtube(selected_devices)
            show_toast(self.parent, "YouTube 초기화 완료", duration=2000, notification_type="success")

    def change_ip_only(self):
        """NekoBox IP만 변경"""
        selected_devices = self.controller.get_selected_devices()

        if not selected_devices:
            messagebox.showwarning(
                "디바이스를 선택하세요",
                "IP를 변경할 디바이스를 먼저 선택해 주세요.\n\n디바이스 탭에서 디바이스를 선택한 후 다시 시도하세요."
            )
            return

        confirm_msg = f"""
선택된 디바이스: {len(selected_devices)}대

인터넷 우회 설정을 변경하여 IP를 바꾸시겠습니까?

효과:
- 새로운 IP 주소로 변경
- Google 차단 우회

소요 시간: 약 1-2분
        """

        if messagebox.askyesno("IP 변경", confirm_msg):
            show_toast(self.parent, "IP 변경 중...", notification_type="info")
            self.controller.change_ip_only(selected_devices)
            show_toast(self.parent, "IP 변경 완료", duration=2000, notification_type="success")

    def _init_progress_bars(self, device_ids: List[str]):
        """진행률 바 초기화"""
        # 기존 위젯 삭제
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        # 각 디바이스별 진행률 바 생성
        self.recovery_devices = {}

        for device_id in device_ids:
            device_frame = ttk.Frame(self.scrollable_frame)
            device_frame.pack(fill=tk.X, padx=5, pady=5)

            # 디바이스 ID 레이블
            device_label = ttk.Label(device_frame, text=device_id, width=25, anchor=tk.W)
            device_label.pack(side=tk.LEFT, padx=5)

            # 진행률 바
            progress_bar = create_progress_bar(device_frame, status="working", length=400, mode='determinate')
            progress_bar.pack(side=tk.LEFT, padx=5)

            # 상태 레이블
            status_label = ttk.Label(device_frame, text="대기중...", width=30, anchor=tk.W)
            status_label.pack(side=tk.LEFT, padx=5)

            # 저장
            self.recovery_devices[device_id] = {
                "progress_bar": progress_bar,
                "status_label": status_label,
                "progress": 0,
                "status": "대기중"
            }

    def on_recovery_update(self, device_id: str, progress: int, status: str):
        """복구 진행 상황 업데이트 콜백"""
        if device_id in self.recovery_devices:
            self.recovery_devices[device_id]["progress_bar"]["value"] = progress
            self.recovery_devices[device_id]["status_label"].config(text=status)
            self.recovery_devices[device_id]["progress"] = progress
            self.recovery_devices[device_id]["status"] = status

            # 완료 체크
            if progress >= 100:
                if "성공" in status or "완료" in status:
                    self.recovery_devices[device_id]["status_label"].config(foreground="green")
                elif "실패" in status or "오류" in status:
                    self.recovery_devices[device_id]["status_label"].config(foreground="red")

        # 모든 디바이스 완료 체크
        all_complete = all(d["progress"] >= 100 for d in self.recovery_devices.values())
        if all_complete:
            self._on_recovery_complete()

    def _on_recovery_complete(self):
        """복구 완료 처리"""
        self._reset_ui()

        # 결과 요약
        success_count = sum(1 for d in self.recovery_devices.values() if "성공" in d["status"] or "완료" in d["status"])
        fail_count = len(self.recovery_devices) - success_count

        result_msg = f"""
복구가 완료되었습니다.

성공: {success_count}대
실패: {fail_count}대

{self._get_failure_help_text(fail_count)}
        """

        # 토스트 알림
        if fail_count == 0:
            show_toast(self.parent, "모든 디바이스 복구 완료!", duration=3000, notification_type="success")
        else:
            show_toast(self.parent, f"복구 완료 (실패 {fail_count}대)", duration=3000, notification_type="warning")

        messagebox.showinfo("복구 완료", result_msg)

    def _get_failure_help_text(self, fail_count: int) -> str:
        """실패 시 도움말 텍스트"""
        if fail_count == 0:
            return "모든 디바이스가 정상적으로 복구되었습니다!"

        return """
실패한 디바이스 해결 방법:
1. 다른 복구 방법 시도 (방법 4 권장)
2. 디바이스 재부팅 후 재시도
3. 방법 4 (반자동)으로 수동 처리
4. 그래도 안되면 관리자에게 문의
        """

    def _reset_ui(self):
        """UI 상태 초기화"""
        self.recovery_in_progress = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)

    def update_target_devices(self, count: int):
        """대상 디바이스 수 업데이트"""
        self.target_devices_label.config(text=f"선택된 디바이스: {count}대")

    # 🆕 Event Handlers (Event Bus Integration)

    def _on_recovery_started(self, device_ids, level):
        """
        Event handler: Update UI when recovery starts.
        
        Triggered by: controller.event_bus.emit('recovery_started', device_ids, level)
        """
        self.recovery_in_progress = True
        self.recovery_devices = {dev_id: {'status': 'starting', 'progress': 0} for dev_id in device_ids}
        self._init_progress_bars(device_ids)
        self.start_button.config(state='disabled')
        self.stop_button.config(state='normal')

    def _on_recovery_progress(self, device_id, progress, message):
        """
        Event handler: Update progress for a device.
        
        Triggered by: controller.event_bus.emit('recovery_progress', device_id, progress, message)
        """
        if device_id in self.recovery_devices:
            self.recovery_devices[device_id]['status'] = message
            self.recovery_devices[device_id]['progress'] = progress
            self.on_recovery_update(device_id, progress, message)

    def _on_recovery_completed(self, device_id, success, message):
        """
        Event handler: Handle recovery completion.
        
        Triggered by: controller.event_bus.emit('recovery_completed', device_id, success, message)
        """
        if device_id in self.recovery_devices:
            self.recovery_devices[device_id]['status'] = 'success' if success else 'failed'
            self.recovery_devices[device_id]['progress'] = 100 if success else -1
            self._on_recovery_complete(device_id, success, message)

    def _on_recovery_failed(self, device_id, error_message):
        """
        Event handler: Handle recovery failure.
        
        Triggered by: controller.event_bus.emit('recovery_failed', device_id, error_message)
        """
        if device_id in self.recovery_devices:
            self.recovery_devices[device_id]['status'] = 'failed'
            self.recovery_devices[device_id]['progress'] = -1
            self._on_recovery_complete(device_id, False, error_message)

    def _on_device_selected(self, device_ids):
        """
        Event handler: Update selected device count when devices are selected.
        
        Triggered by: controller.event_bus.emit('device_selected', device_ids)
        """
        self.update_target_devices(len(device_ids))
