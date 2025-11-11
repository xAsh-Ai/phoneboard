"""
Device Management Panel
디바이스 상태 모니터링 및 제어

[2025-10-31 업데이트]
- IP 파이프라인 검증 상태 표시
- ProxyStatusBadge를 사용한 validation 시각화
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Dict, Optional
from gui.dialogs import show_toast
from gui.proxy_status_badge import ProxyStatusBadge
from gui.components.tooltip import UniversalTooltip, TooltipManager
from gui.constants import (
    ACTION_EMOJIS, DEVICE_EMOJIS,
    STATUS_COLORS, TEXT_COLORS, BG_COLORS,
    get_device_status_style, get_button_style
)
from gui.components.colored_widgets import ColoredButton, apply_selection_colors


class DevicePanel:
    """디바이스 관리 패널"""

    def __init__(self, parent, controller):
        self.parent = parent
        self.controller = controller
        self.frame = ttk.Frame(parent)

        # 선택된 디바이스들
        self.selected_devices = set()

        # 정렬 상태
        self.sort_column = "device_number"  # 기본 정렬: Laixi 번호
        self.sort_reverse = False  # False = 오름차순 (3, 4, 5, 6...)

        # 툴팁 매니저 초기화
        self.tooltip_manager = TooltipManager()
        self.tooltip_manager.load_from_json("config/tooltips.json")

        # 🆕 Subscribe to event bus for automatic updates
        controller.event_bus.subscribe('devices_refreshed', self._on_devices_refreshed)
        controller.event_bus.subscribe('device_status_changed', self._on_device_status_changed)

        self._create_ui()

    def _create_ui(self):
        """UI 생성"""
        # 상단: 요약 정보
        self._create_summary_section()

        # 중간: 디바이스 목록
        self._create_device_list()

        # 하단: 빠른 작업 버튼
        self._create_quick_actions()

    def _create_summary_section(self):
        """요약 정보 섹션"""
        summary_frame = ttk.LabelFrame(self.frame, text="전체 상태", padding=10)
        summary_frame.pack(fill=tk.X, padx=10, pady=5)

        # 2x2 그리드
        ttk.Label(summary_frame, text="연결된 디바이스:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.summary_devices_label = ttk.Label(summary_frame, text="0/16", font=("Arial", 12, "bold"))
        self.summary_devices_label.grid(row=0, column=1, sticky=tk.W, padx=5)

        ttk.Label(summary_frame, text="작업 대기:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.summary_queue_label = ttk.Label(summary_frame, text="0", font=("Arial", 12, "bold"))
        self.summary_queue_label.grid(row=0, column=3, sticky=tk.W, padx=5)

        ttk.Label(summary_frame, text="작업 실행중:").grid(row=1, column=0, sticky=tk.W, padx=5)
        self.summary_active_label = ttk.Label(summary_frame, text="0", font=("Arial", 12, "bold"))
        self.summary_active_label.grid(row=1, column=1, sticky=tk.W, padx=5)

        ttk.Label(summary_frame, text="금일 완료:").grid(row=1, column=2, sticky=tk.W, padx=5)
        self.summary_completed_label = ttk.Label(summary_frame, text="0", font=("Arial", 12, "bold"))
        self.summary_completed_label.grid(row=1, column=3, sticky=tk.W, padx=5)

    def _create_device_list(self):
        """디바이스 목록 (TreeView)"""
        list_frame = ttk.LabelFrame(self.frame, text="디바이스 목록", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 상단: 버튼
        button_frame = ttk.Frame(list_frame)
        button_frame.pack(fill=tk.X, pady=(0, 5))

        # 전체 선택 버튼
        select_all_btn = ttk.Button(
            button_frame,
            text=f"{ACTION_EMOJIS['add']} 전체 선택",
            command=self.select_all
        )
        select_all_btn.pack(side=tk.LEFT, padx=2)
        self.tooltip_manager.apply_to_widget(select_all_btn, "device_panel.select_all_button")

        # 선택 해제 버튼
        deselect_all_btn = ttk.Button(
            button_frame,
            text=f"{ACTION_EMOJIS['remove']} 선택 해제",
            command=self.deselect_all
        )
        deselect_all_btn.pack(side=tk.LEFT, padx=2)
        self.tooltip_manager.apply_to_widget(deselect_all_btn, "device_panel.deselect_all_button")

        # 새로고침 버튼 (툴팁 없음 - 명확함)
        refresh_btn = ttk.Button(
            button_frame,
            text=f"{ACTION_EMOJIS['refresh']} 새로고침",
            command=self.refresh
        )
        refresh_btn.pack(side=tk.LEFT, padx=2)

        ttk.Label(button_frame, text="").pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 필터 콤보박스
        self.filter_var = tk.StringVar(value="전체")
        filter_combo = ttk.Combobox(
            button_frame,
            textvariable=self.filter_var,
            values=["전체", "연결됨", "작업중", "대기", "오류"],
            state="readonly",
            width=10
        )
        filter_combo.pack(side=tk.RIGHT, padx=2)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())
        # 콤보박스에는 전체 필터 설명만 추가 (값별 설명은 tooltips.json에 있지만 콤보박스 특성상 적용 어려움)
        UniversalTooltip(filter_combo, "디바이스를 상태별로 필터링합니다\n\n전체: 모든 디바이스\n연결됨: 연결된 디바이스만\n작업중: 작업 실행 중인 디바이스만\n대기: 작업 대기 중인 디바이스만\n오류: 오류 상태인 디바이스만")

        ttk.Label(button_frame, text="필터:").pack(side=tk.RIGHT, padx=(10, 2))

        # TreeView + 스크롤바
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        # 스크롤바
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # TreeView
        # NOTE: youtube_status 컬럼 주석 처리 (YouTube APK 자동 설치 기능 미사용)
        # columns = ("name", "device_number", "short_id", "proxy", "status", "youtube_status", "queue_size", "last_active")
        columns = ("name", "device_number", "short_id", "proxy", "status", "queue_size", "last_active")
        self.tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="tree headings",
            selectmode="extended",
            yscrollcommand=scrollbar.set
        )
        scrollbar.config(command=self.tree.yview)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # 컬럼 설정
        self.tree.heading("#0", text="선택")
        self.tree.heading("name", text="이름")
        self.tree.heading("device_number", text="번호")
        self.tree.heading("short_id", text="기기 번호")
        self.tree.heading("proxy", text="중계 서버")
        self.tree.heading("status", text="상태")
        # NOTE: YouTube 상태 컬럼 주석 처리 (YouTube APK 자동 설치 기능 미사용)
        # self.tree.heading("youtube_status", text="YouTube 상태")
        self.tree.heading("queue_size", text="대기")
        self.tree.heading("last_active", text="마지막 활동")

        self.tree.column("#0", width=50, stretch=False)
        self.tree.column("name", width=100)
        self.tree.column("device_number", width=60)
        self.tree.column("short_id", width=80)
        self.tree.column("proxy", width=250)
        self.tree.column("status", width=100)
        # NOTE: YouTube 상태 컬럼 주석 처리 (YouTube APK 자동 설치 기능 미사용)
        # self.tree.column("youtube_status", width=120)
        self.tree.column("queue_size", width=60)
        self.tree.column("last_active", width=150)

        # Configure status color tags
        self.tree.tag_configure("connected_ok", foreground=STATUS_COLORS["success"])
        self.tree.tag_configure("warning", foreground=STATUS_COLORS["warning"])
        self.tree.tag_configure("error", foreground=STATUS_COLORS["error"])
        self.tree.tag_configure("working", foreground=STATUS_COLORS["info"])
        self.tree.tag_configure("recovery", foreground=STATUS_COLORS["warning"])
        self.tree.tag_configure("idle", foreground=STATUS_COLORS["working"])

        # Apply selection colors
        apply_selection_colors(self.tree)

        # 이벤트 바인딩
        self.tree.bind("<ButtonRelease-1>", self.on_select)
        self.tree.bind("<Double-Button-1>", self.on_double_click)

        # 컨텍스트 메뉴
        self.context_menu = tk.Menu(self.tree, tearoff=0)
        self.context_menu.add_command(label="디바이스 상세 정보", command=self.show_device_details)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="YouTube 시작", command=self.start_youtube)
        self.context_menu.add_command(label="YouTube 중지", command=self.stop_youtube)
        self.context_menu.add_command(label="YouTube 데이터 초기화", command=self.reset_youtube)
        self.context_menu.add_separator()
        self.context_menu.add_command(label=f"{DEVICE_EMOJIS['network']} 인터넷 우회 연결", command=self.connect_vpn)
        self.context_menu.add_command(label=f"{DEVICE_EMOJIS['network']} 인터넷 우회 해제", command=self.disconnect_vpn)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="복구 시작", command=self.start_recovery)

        self.tree.bind("<Button-3>", self.show_context_menu)

        # 색상 범례 추가
        self._create_color_legend(list_frame)

    def _create_color_legend(self, parent):
        """색상 범례 표시"""
        legend_frame = ttk.Frame(parent)
        legend_frame.pack(fill=tk.X, pady=(5, 0))

        ttk.Label(legend_frame, text="상태 색상:", font=("Arial", 9, "bold")).pack(side=tk.LEFT, padx=5)

        # 각 상태별 색상 표시
        legends = [
            ("🟢 정상", "#E8F5E9"),
            ("🔵 작업중", "#E3F2FD"),
            ("🔴 오류", "#FFEBEE"),
            ("🟡 주의", "#FFF9C4"),
            ("🟠 복구중", "#FFE0B2"),
            ("⚪ 대기", "#F5F5F5")
        ]

        for text, color in legends:
            # 색상 박스
            box = tk.Label(
                legend_frame,
                text="  ",
                background=color,
                relief=tk.SOLID,
                borderwidth=1
            )
            box.pack(side=tk.LEFT, padx=2)

            # 텍스트 레이블
            label = ttk.Label(legend_frame, text=text, font=("Arial", 8))
            label.pack(side=tk.LEFT, padx=(0, 10))

    def _create_quick_actions(self):
        """빠른 작업 버튼"""
        action_frame = ttk.LabelFrame(self.frame, text="빠른 작업 (선택된 디바이스)", padding=10)
        action_frame.pack(fill=tk.X, padx=10, pady=5)

        # 복구 시작 버튼
        recovery_btn = ColoredButton(
            action_frame,
            text=f"{ACTION_EMOJIS['start']} 복구 시작",
            command=self.start_recovery,
            button_type="success",
            width=15,
            tooltip="Start recovery process for selected devices"
        )
        recovery_btn.pack(side=tk.LEFT, padx=5)
        self.tooltip_manager.apply_to_widget(recovery_btn, "device_panel.recovery_button")

        # 일시정지 버튼
        pause_btn = ColoredButton(
            action_frame,
            text=f"{ACTION_EMOJIS['pause']} 일시정지",
            command=self.pause_devices,
            button_type="warning",
            width=15,
            tooltip="Pause all tasks on selected devices"
        )
        pause_btn.pack(side=tk.LEFT, padx=5)
        self.tooltip_manager.apply_to_widget(pause_btn, "device_panel.pause_button")

        # 재시작 버튼
        restart_btn = ColoredButton(
            action_frame,
            text=f"{ACTION_EMOJIS['refresh']} 재시작",
            command=self.restart_devices,
            button_type="primary",
            width=15,
            tooltip="Restart selected devices"
        )
        restart_btn.pack(side=tk.LEFT, padx=5)
        self.tooltip_manager.apply_to_widget(restart_btn, "device_panel.restart_button")

        # YouTube 초기화 버튼
        youtube_reset_btn = ColoredButton(
            action_frame,
            text=f"{ACTION_EMOJIS['refresh']} YouTube 초기화",
            command=self.reset_youtube,
            button_type="secondary",
            width=15,
            tooltip="Reset YouTube app on selected devices"
        )
        youtube_reset_btn.pack(side=tk.LEFT, padx=5)
        self.tooltip_manager.apply_to_widget(youtube_reset_btn, "device_panel.youtube_reset_button")

        # 화면 크기 통일 버튼
        standardize_btn = ColoredButton(
            action_frame,
            text=f"{DEVICE_EMOJIS['device']} 화면 크기 통일",
            command=self.standardize_displays,
            button_type="info",
            width=15,
            tooltip="Standardize display settings across all devices"
        )
        standardize_btn.pack(side=tk.LEFT, padx=5)
        self.tooltip_manager.apply_to_widget(standardize_btn, "device_panel.standardize_button")

        # 인터넷 설정 버튼
        nekobox_btn = ColoredButton(
            action_frame,
            text=f"{DEVICE_EMOJIS['network']} 인터넷 설정 (안정적)",
            command=self.deploy_nekobox_robust,
            button_type="primary",
            width=22,
            tooltip="Deploy NekoBox VPN profiles (100% success rate)"
        )
        nekobox_btn.pack(side=tk.LEFT, padx=5)
        self.tooltip_manager.apply_to_widget(nekobox_btn, "device_panel.nekobox_deploy_button")

    def refresh(self):
        """디바이스 목록 새로고침"""
        devices = self.controller.get_devices()

        # Laixi 번호 기준으로 정렬
        devices = self._sort_devices(devices)

        self._populate_tree(devices)
        self._update_summary(devices)

    # 🆕 Event Handlers (Event Bus Integration)

    def _on_devices_refreshed(self, devices):
        """
        Event handler: Automatically refresh panel when devices are refreshed.
        
        Triggered by: controller.event_bus.emit('devices_refreshed', devices)
        Replaces: Manual F5 refresh requirement
        """
        # Sort and display updated device list
        devices = self._sort_devices(devices)
        self._populate_tree(devices)
        self._update_summary(devices)

    def _on_device_status_changed(self, device_id, new_status):
        """
        Event handler: Update single device status without full refresh.
        
        Triggered by: controller.event_bus.emit('device_status_changed', device_id, status)
        Benefit: Faster updates for individual device state changes
        """
        # Find device in tree and update its status tag
        for item in self.tree.get_children():
            values = self.tree.item(item, 'values')
            if values and values[1] == device_id:  # values[1] is device_id column
                # Update status tag
                tag = self._get_status_tag(new_status)
                self.tree.item(item, tags=(tag,))
                break

    def _sort_devices(self, devices: List[Dict]) -> List[Dict]:
        """디바이스 목록을 Laixi 번호 기준으로 정렬"""
        try:
            # device_number 기준으로 정렬
            # "?"는 맨 뒤로 보냄
            def sort_key(device):
                num = device.get("device_number", "?")
                if num == "?":
                    return float('inf')  # "?"는 맨 뒤로
                try:
                    return int(num)
                except (ValueError, TypeError):
                    return float('inf')

            sorted_devices = sorted(devices, key=sort_key, reverse=self.sort_reverse)
            return sorted_devices
        except Exception as e:
            print(f"[ERROR] Failed to sort devices: {e}")
            return devices  # 정렬 실패 시 원본 반환

    def _populate_tree(self, devices: List[Dict]):
        """TreeView에 디바이스 데이터 채우기"""
        # 기존 항목 삭제
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 새 데이터 추가
        for device in devices:
            # 체크박스 아이콘 (선택 여부에 따라)
            checkbox = "[v]" if device["device_id"] in self.selected_devices else "[ ]"

            # 상태에 따른 태그 (YouTube 상태는 더 이상 고려하지 않음)
            status = device.get("status", "Unknown")
            # NOTE: YouTube 상태 기반 태그 결정 주석 처리 (YouTube APK 자동 설치 기능 미사용)
            # youtube_status = device.get("youtube_status", "Unknown")
            # tag = self._get_status_tag(status, youtube_status)
            tag = self._get_status_tag(status)

            # 친화적인 이름 표시 사용
            display_name = device.get("display_name", f"디바이스 {device.get('device_number', '?')}")
            short_id = device.get("short_id", device.get("device_id", "Unknown")[-4:])

            # 프록시 정보 포맷팅 (IP 파이프라인 검증 상태 포함)
            proxy_info = device.get("proxy")
            if proxy_info and proxy_info.get("ip"):
                proxy_display = ProxyStatusBadge.format_badge_text(
                    ip=proxy_info['ip'],
                    port=proxy_info['port'],
                    protocol=proxy_info.get('protocol', 'unknown'),
                    validation_status=proxy_info.get('validation_status', 'unknown'),
                    health_check_passed=proxy_info.get('health_check_passed'),
                    has_auth=bool(proxy_info.get('username'))
                )
            else:
                proxy_display = "N/A ✗"

            # NOTE: YouTube 상태 컬럼 제거 (YouTube APK 자동 설치 기능 미사용)
            self.tree.insert(
                "",
                tk.END,
                text=checkbox,
                values=(
                    display_name,
                    device.get("device_number", "?"),  # Laixi 디바이스 번호
                    short_id,
                    proxy_display,  # 프록시 IP:Port (PROTOCOL) 🔐
                    status,
                    # device.get("youtube_status", "N/A"),  # 주석 처리됨
                    device.get("queue_size", 0),
                    device.get("last_active", "N/A")
                ),
                tags=(tag,)
            )

        # 태그 배경색 설정 (파스텔 톤으로 가독성 유지)
        self.tree.tag_configure("connected_ok", background="#E8F5E9", foreground="black")  # 밝은 초록 (정상)
        self.tree.tag_configure("working", background="#E3F2FD", foreground="black")  # 밝은 파랑 (작업중)
        self.tree.tag_configure("error", background="#FFEBEE", foreground="black")  # 밝은 빨강 (오류)
        self.tree.tag_configure("warning", background="#FFF9C4", foreground="black")  # 밝은 노랑 (주의)
        self.tree.tag_configure("idle", background="#F5F5F5", foreground="gray")  # 밝은 회색 (대기)
        self.tree.tag_configure("recovery", background="#FFE0B2", foreground="black")  # 밝은 주황 (복구중)  # 밝은 주황 (복구중)

    def _get_status_tag(self, status: str, youtube_status: str = "Unknown") -> str:
        """상태에 따른 태그 반환 (YouTube 상태 고려 주석 처리됨)"""
        status_lower = status.lower()
        # NOTE: YouTube 상태 기반 로직 주석 처리 (YouTube APK 자동 설치 기능 미사용)
        # youtube_lower = youtube_status.lower()

        # 우선순위: 오류 > 복구중 > 작업중 > 경고 > 정상 > 대기

        # 오류 상태
        if "오류" in status_lower or "error" in status_lower:
            return "error"

        # 복구 중
        if "복구" in status_lower or "recovery" in status_lower:
            return "recovery"

        # 작업 실행 중
        if "작업" in status_lower or "working" in status_lower:
            return "working"

        # 연결되어 있는 경우
        if "연결" in status_lower or "connected" in status_lower:
            # NOTE: YouTube 설치 여부 확인 로직 주석 처리 (YouTube APK 자동 설치 기능 미사용)
            # if "설치됨" in youtube_lower or "installed" in youtube_lower:
            #     return "connected_ok"  # 정상 (초록)
            # elif "미설치" in youtube_lower or "not installed" in youtube_lower:
            #     return "warning"  # 주의 필요 (노랑)
            # else:
            #     return "connected_ok"  # YouTube 상태 불명확하면 일단 정상
            return "connected_ok"  # YouTube 상태 무시하고 연결됨이면 정상

        # 대기 상태
        if "대기" in status_lower or "idle" in status_lower:
            return "idle"

        # 기본값
        return "idle"

    def _update_summary(self, devices: List[Dict]):
        """요약 정보 업데이트"""
        total_devices = len(devices)
        queue_total = sum(d.get("queue_size", 0) for d in devices)
        active_count = sum(1 for d in devices if "작업" in d.get("status", "") or "working" in d.get("status", "").lower())
        completed_today = sum(d.get("completed_today", 0) for d in devices)

        self.summary_devices_label.config(text=f"{total_devices}/16")
        self.summary_queue_label.config(text=str(queue_total))
        self.summary_active_label.config(text=str(active_count))
        self.summary_completed_label.config(text=str(completed_today))

    def on_select(self, event):
        """TreeView 선택 이벤트 - 체크박스 컬럼만 토글"""
        # 클릭한 영역 확인
        region = self.tree.identify_region(event.x, event.y)
        item = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)

        # 체크박스 컬럼(#0)을 클릭한 경우만 처리
        if item and column == "#0":
            # TreeView에서 값 가져오기
            # values: (display_name, device_number, short_id, ip, proxy, status, youtube_status, queue_size, last_active)
            values = self.tree.item(item, "values")
            if not values:
                return

            display_name = values[0]
            short_id = values[2]  # device_number 추가로 인덱스 변경됨

            # 모든 디바이스에서 short_id로 찾기 (더 정확함)
            devices = self.controller.get_devices()
            device_id = None
            for device in devices:
                if device.get("short_id") == short_id:
                    device_id = device["device_id"]
                    break

            if device_id:
                # 토글 방식으로 선택/해제
                if device_id in self.selected_devices:
                    self.selected_devices.remove(device_id)
                else:
                    self.selected_devices.add(device_id)
                self.refresh()
                
                # 🆕 Emit device selection event for other panels
                self.controller.event_bus.emit('device_selected', list(self.selected_devices))

    def on_double_click(self, event):
        """더블클릭 이벤트"""
        item = self.tree.identify_row(event.y)
        if item:
            self.show_device_details()

    def show_context_menu(self, event):
        """컨텍스트 메뉴 표시"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def select_all(self):
        """전체 선택"""
        devices = self.controller.get_devices()
        self.selected_devices = set(d["device_id"] for d in devices)
        self.refresh()

    def deselect_all(self):
        """선택 해제"""
        self.selected_devices.clear()
        self.refresh()

    def apply_filter(self):
        """필터 적용"""
        # TODO: 필터링 로직 구현
        pass

    def show_device_details(self):
        """디바이스 상세 정보"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        # display_name에서 device_id 찾기
        display_name = self.tree.item(selection[0], "values")[0]
        devices = self.controller.get_devices()
        device_id = None
        for device in devices:
            if device.get("display_name") == display_name:
                device_id = device["device_id"]
                break

        if not device_id:
            messagebox.showerror("오류", "디바이스 정보를 찾을 수 없습니다.")
            return

        details = self.controller.get_device_details(device_id)

        # 프록시 정보 포맷팅 (Enhanced with auth status)
        proxy_info = details.get('proxy')
        if proxy_info and proxy_info.get('ip'):
            protocol = proxy_info.get('protocol', 'unknown').upper()
            if proxy_info.get('username'):
                auth_status = f"✓ 인증 ({proxy_info.get('username')})"
            else:
                auth_status = "✗ 인증 없음"
            proxy_text = f"{proxy_info['ip']}:{proxy_info['port']} ({protocol}) - {auth_status}"
        else:
            proxy_text = "N/A (미설정)"

        # NOTE: YouTube 상태/버전 정보 주석 처리 (YouTube APK 자동 설치 기능 미사용)
        detail_text = f"""
이름: {details.get('display_name', 'N/A')}
디바이스 ID (끝4자리): {details.get('short_id', 'N/A')}
전체 ID: {details.get('device_id', 'N/A')}
모델: {details.get('model', 'N/A')}
Android 버전: {details.get('android_version', 'N/A')}
상태: {details.get('status', 'N/A')}

프록시: {proxy_text}

NekoBox 상태: {details.get('nekobox_status', 'N/A')}
VPN 연결: {details.get('vpn_connected', 'N/A')}

작업 큐: {details.get('queue_size', 0)}
금일 완료: {details.get('completed_today', 0)}
마지막 활동: {details.get('last_active', 'N/A')}
        """

        messagebox.showinfo(f"디바이스 정보 - {display_name}", detail_text)

    def start_youtube(self):
        """YouTube 시작"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스에서 YouTube 시작 중...", notification_type="info")
        self.controller.start_youtube(list(self.selected_devices))
        show_toast(self.parent, "YouTube 시작 완료", duration=2000, notification_type="success")

    def stop_youtube(self):
        """YouTube 중지"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스 YouTube 중지 중...", notification_type="info")
        self.controller.stop_youtube(list(self.selected_devices))
        show_toast(self.parent, "YouTube 중지 완료", duration=2000, notification_type="success")

    def reset_youtube(self):
        """YouTube 데이터 초기화"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        if messagebox.askyesno("확인", f"{len(self.selected_devices)}대 디바이스의 YouTube 데이터를 초기화하시겠습니까?"):
            show_toast(self.parent, "YouTube 데이터 초기화 중...", notification_type="info")
            self.controller.reset_youtube(list(self.selected_devices))
            show_toast(self.parent, "YouTube 초기화 완료", duration=2000, notification_type="success")

    def connect_vpn(self):
        """VPN 연결"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스 VPN 연결 중...", notification_type="info")
        self.controller.connect_vpn(list(self.selected_devices))
        show_toast(self.parent, "VPN 연결 완료", duration=2000, notification_type="success")

    def disconnect_vpn(self):
        """VPN 해제"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스 VPN 해제 중...", notification_type="info")
        self.controller.disconnect_vpn(list(self.selected_devices))
        show_toast(self.parent, "VPN 해제 완료", duration=2000, notification_type="success")

    def start_recovery(self):
        """복구 시작"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        if messagebox.askyesno("확인", f"{len(self.selected_devices)}대 디바이스의 복구를 시작하시겠습니까?"):
            self.controller.start_recovery(list(self.selected_devices))

    def pause_devices(self):
        """디바이스 일시정지"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스 일시정지 중...", notification_type="info")
        self.controller.pause_devices(list(self.selected_devices))
        show_toast(self.parent, "일시정지 완료", duration=2000, notification_type="success")

    def restart_devices(self):
        """디바이스 재시작"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스 재시작 중...", notification_type="info")
        self.controller.restart_devices(list(self.selected_devices))
        show_toast(self.parent, "재시작 완료", duration=2000, notification_type="success")

    # ========== 🆕 새로운 메서드들 ==========

    def standardize_displays(self):
        """디바이스 디스플레이 표준화"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        if messagebox.askyesno("확인", f"{len(self.selected_devices)}대 디바이스의 디스플레이를 표준화하시겠습니까?\n(density=560, font_scale=1.1)"):
            show_toast(self.parent, "디스플레이 표준화 중...", notification_type="info")
            self.controller.standardize_device_display(list(self.selected_devices))
            show_toast(self.parent, "표준화 완료", duration=2000, notification_type="success")

    def deploy_nekobox_robust(self):
        """인터넷 우회 설정 (안정적 방식)"""
        if not self.selected_devices:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        # 서버 정보 입력 다이얼로그
        dialog = tk.Toplevel(self.parent)
        dialog.title("🌐 인터넷 우회 설정")
        dialog.geometry("400x300")
        dialog.transient(self.parent)
        dialog.grab_set()

        ttk.Label(dialog, text="SOCKS5 서버 정보 입력", font=("Arial", 12, "bold")).pack(pady=10)

        # 입력 필드들
        input_frame = ttk.Frame(dialog)
        input_frame.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

        ttk.Label(input_frame, text="서버 IP:").grid(row=0, column=0, sticky=tk.W, pady=5)
        server_entry = ttk.Entry(input_frame, width=30)
        server_entry.grid(row=0, column=1, pady=5)
        server_entry.insert(0, "211.254.24.43")  # 기본값

        ttk.Label(input_frame, text="포트:").grid(row=1, column=0, sticky=tk.W, pady=5)
        port_entry = ttk.Entry(input_frame, width=30)
        port_entry.grid(row=1, column=1, pady=5)
        port_entry.insert(0, "4020")  # 기본값

        ttk.Label(input_frame, text="사용자명:").grid(row=2, column=0, sticky=tk.W, pady=5)
        username_entry = ttk.Entry(input_frame, width=30)
        username_entry.grid(row=2, column=1, pady=5)
        username_entry.insert(0, "nicegolf")  # 기본값

        ttk.Label(input_frame, text="비밀번호:").grid(row=3, column=0, sticky=tk.W, pady=5)
        password_entry = ttk.Entry(input_frame, width=30, show="*")
        password_entry.grid(row=3, column=1, pady=5)
        password_entry.insert(0, "1234")  # 기본값

        # 버튼들
        def deploy_robust():
            server = server_entry.get().strip()
            port_str = port_entry.get().strip()
            username = username_entry.get().strip()
            password = password_entry.get().strip()

            if not server or not port_str or not username or not password:
                messagebox.showwarning("경고", "모든 필드를 입력하세요.", parent=dialog)
                return

            try:
                port = int(port_str)
            except ValueError:
                messagebox.showwarning("경고", "포트는 숫자여야 합니다.", parent=dialog)
                return

            dialog.destroy()
            show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스에 인터넷 설정 중... (안정적)", notification_type="info")
            self.controller.deploy_nekobox_profile_robust(
                list(self.selected_devices),
                server, port, username, password
            )
            show_toast(self.parent, "자동 설정 시작됨 (로그 확인)", duration=3000, notification_type="success")

        def deploy_batch():
            server = server_entry.get().strip()
            port_str = port_entry.get().strip()
            username = username_entry.get().strip()
            password = password_entry.get().strip()

            if not server or not port_str or not username or not password:
                messagebox.showwarning("경고", "모든 필드를 입력하세요.", parent=dialog)
                return

            try:
                port = int(port_str)
            except ValueError:
                messagebox.showwarning("경고", "포트는 숫자여야 합니다.", parent=dialog)
                return

            dialog.destroy()
            show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스에 순차 설정 중...", notification_type="info")
            self.controller.deploy_nekobox_batch(
                list(self.selected_devices),
                server, port, username, password
            )
            show_toast(self.parent, "순차 설정 시작됨 (로그 확인)", duration=3000, notification_type="success")

        def deploy_parallel():
            server = server_entry.get().strip()
            port_str = port_entry.get().strip()
            username = username_entry.get().strip()
            password = password_entry.get().strip()

            if not server or not port_str or not username or not password:
                messagebox.showwarning("경고", "모든 필드를 입력하세요.", parent=dialog)
                return

            try:
                port = int(port_str)
            except ValueError:
                messagebox.showwarning("경고", "포트는 숫자여야 합니다.", parent=dialog)
                return

            dialog.destroy()
            show_toast(self.parent, f"{len(self.selected_devices)}대 디바이스에 동시 설정 중... (최대 5개)", notification_type="info")
            self.controller.deploy_nekobox_parallel(
                list(self.selected_devices),
                server, port, username, password,
                max_concurrent=5
            )
            show_toast(self.parent, "동시 설정 시작됨 (로그 확인)", duration=3000, notification_type="success")

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)

        ttk.Button(button_frame, text="안정적 방식 (개별)", command=deploy_robust).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="차례로 설정 (순차)", command=deploy_batch).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="동시 설정 (병렬)", command=deploy_parallel).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="취소", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

from gui.components.tooltip import UniversalTooltip, TooltipManager
