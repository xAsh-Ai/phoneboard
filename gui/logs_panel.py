"""
Logs Panel
실시간 로그 모니터링 및 관리
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from typing import Optional

from gui.constants import LOG_STYLES, TEXT_COLORS, BG_COLORS, get_log_style
from gui.components.colored_widgets import ColoredButton, LogText


class LogsPanel:
    """로그 패널"""

    def __init__(self, parent, controller):
        self.parent = parent
        self.controller = controller
        self.frame = ttk.Frame(parent)

        # 로그 버퍼
        self.log_buffer = []
        self.max_log_lines = 10000

        # 자동 스크롤
        self.auto_scroll = True

        # 🆕 Subscribe to ALL events for comprehensive logging
        self._subscribe_to_all_events()

        self._create_ui()
        
    def _subscribe_to_all_events(self):
        """Subscribe to all event types for automatic logging."""
        event_subscriptions = [
            ('devices_refreshed', lambda devices: self.add_log('INFO', f'{len(devices)}대 디바이스 새로고침 완료')),
            ('device_status_changed', lambda device_id, status: self.add_log('INFO', f'디바이스 {device_id} 상태 변경: {status}')),
            ('recovery_started', lambda device_ids, level: self.add_log('INFO', f'복구 시작 (레벨 {level}): {len(device_ids)}대')),
            ('recovery_progress', lambda device_id, progress, msg: self.add_log('INFO', f'[{device_id}] {msg} ({progress}%)')),
            ('recovery_completed', lambda device_id, success, msg: self.add_log('INFO' if success else 'WARNING', f'[{device_id}] 복구 완료: {msg}')),
            ('recovery_failed', lambda device_id, error: self.add_log('ERROR', f'[{device_id}] 복구 실패: {error}')),
            ('account_login_started', lambda device_id, email: self.add_log('INFO', f'[{device_id}] 로그인 시작: {email}')),
            ('account_login_completed', lambda device_id, success, msg: self.add_log('INFO' if success else 'WARNING', f'[{device_id}] 로그인 {msg}')),
            ('account_pool_changed', lambda: self.add_log('INFO', '계정 풀 업데이트됨')),
            ('nekobox_deploy_complete', lambda device_id, success: self.add_log('INFO' if success else 'ERROR', f'[{device_id}] NekoBox 배포 {"성공" if success else "실패"}')),
            ('vpn_status_changed', lambda device_id, connected: self.add_log('INFO', f'[{device_id}] VPN {"연결됨" if connected else "연결 해제됨"}')),
            ('settings_changed', lambda: self.add_log('INFO', '설정 저장됨')),
        ]
        
        for event_name, callback in event_subscriptions:
            self.controller.event_bus.subscribe(event_name, callback)

    def _create_ui(self):
        """UI 생성"""
        # 상단: 제어 버튼 및 필터
        self._create_control_section()

        # 중간: 로그 출력 영역
        self._create_log_display()

        # 하단: 통계 정보
        self._create_stats_section()

    def _create_control_section(self):
        """제어 섹션"""
        control_frame = ttk.Frame(self.frame)
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        # 왼쪽: 버튼
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(side=tk.LEFT)

        ColoredButton(
            button_frame,
            text="새로고침",
            command=self.refresh_logs,
            button_type="primary",
            width=12,
            tooltip="Reload all logs from buffer"
        ).pack(side=tk.LEFT, padx=2)

        ColoredButton(
            button_frame,
            text="로그 저장",
            command=self.save_logs,
            button_type="success",
            width=12,
            tooltip="Save current logs to file"
        ).pack(side=tk.LEFT, padx=2)

        ColoredButton(
            button_frame,
            text="전체 삭제",
            command=self.clear_logs,
            button_type="danger",
            width=12,
            tooltip="Clear all log entries"
        ).pack(side=tk.LEFT, padx=2)

        ttk.Separator(button_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)

        # 자동 스크롤 체크박스
        self.auto_scroll_var = tk.BooleanVar(value=True)
        auto_scroll_check = ttk.Checkbutton(
            button_frame,
            text="자동 스크롤",
            variable=self.auto_scroll_var,
            command=self.toggle_auto_scroll
        )
        auto_scroll_check.pack(side=tk.LEFT, padx=5)

        # 오른쪽: 필터
        filter_frame = ttk.Frame(control_frame)
        filter_frame.pack(side=tk.RIGHT)

        ttk.Label(filter_frame, text="레벨 필터:").pack(side=tk.LEFT, padx=5)

        self.filter_var = tk.StringVar(value="전체")
        filter_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.filter_var,
            values=["전체", "INFO", "WARNING", "CRITICAL", "ERROR"],
            state="readonly",
            width=12
        )
        filter_combo.pack(side=tk.LEFT, padx=2)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())

        # 검색
        ttk.Label(filter_frame, text="검색:").pack(side=tk.LEFT, padx=(10, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.LEFT, padx=2)
        search_entry.bind("<Return>", lambda e: self.search_logs())

        ColoredButton(
            filter_frame,
            text="검색",
            command=self.search_logs,
            button_type="info",
            width=8,
            tooltip="Search logs for text"
        ).pack(side=tk.LEFT, padx=2)

    def _create_log_display(self):
        """로그 출력 영역"""
        log_frame = ttk.LabelFrame(self.frame, text="로그", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Text 위젯 + 스크롤바
        text_frame = ttk.Frame(log_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)

        # 수직 스크롤바
        v_scrollbar = ttk.Scrollbar(text_frame)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 수평 스크롤바
        h_scrollbar = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        # Text 위젯 - LogText로 교체 (자동 색상 적용)
        self.log_text = LogText(
            text_frame,
            wrap=tk.NONE,  # 자동 줄바꿈 없음
            yscrollcommand=v_scrollbar.set,
            xscrollcommand=h_scrollbar.set,
            font=("Consolas", 9),
            bg="#212529",  # 어두운 배경색 (constants 사용)
            fg=TEXT_COLORS["white"],
            state=tk.DISABLED
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        v_scrollbar.config(command=self.log_text.yview)
        h_scrollbar.config(command=self.log_text.xview)

        # LogText가 자동으로 태그 설정 - 추가로 TIMESTAMP 태그만 설정
        self.log_text.tag_config("TIMESTAMP", foreground=TEXT_COLORS["secondary"])

    def _create_stats_section(self):
        """통계 섹션"""
        stats_frame = ttk.Frame(self.frame)
        stats_frame.pack(fill=tk.X, padx=10, pady=5)

        # 통계 레이블
        self.stats_label = ttk.Label(
            stats_frame,
            text="총 로그: 0 | INFO: 0 | WARNING: 0 | CRITICAL: 0 | ERROR: 0",
            foreground="gray"
        )
        self.stats_label.pack(side=tk.LEFT)

    def add_log(self, level: str, message: str, device_id: Optional[str] = None):
        """로그 추가"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        # 로그 항목 생성
        if device_id:
            log_entry = f"[{timestamp}] [{level}] [{device_id}] {message}"
        else:
            log_entry = f"[{timestamp}] [{level}] {message}"

        # 버퍼에 추가
        self.log_buffer.append({
            "timestamp": timestamp,
            "level": level,
            "device_id": device_id,
            "message": message,
            "full_text": log_entry
        })

        # 버퍼 크기 제한
        if len(self.log_buffer) > self.max_log_lines:
            self.log_buffer = self.log_buffer[-self.max_log_lines:]

        # Text 위젯에 추가
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_entry + "\n", level)
        self.log_text.config(state=tk.DISABLED)

        # 자동 스크롤
        if self.auto_scroll:
            self.log_text.see(tk.END)

        # 통계 업데이트
        self._update_stats()

    def refresh_logs(self):
        """로그 새로고침 (컨트롤러로부터 최신 로그 가져오기)"""
        logs = self.controller.get_logs()
        self.clear_logs()
        for log in logs:
            self.add_log(log["level"], log["message"], log.get("device_id"))

    def clear_logs(self):
        """로그 전체 삭제"""
        if messagebox.askyesno("확인", "모든 로그를 삭제하시겠습니까?"):
            self.log_buffer.clear()
            self.log_text.config(state=tk.NORMAL)
            self.log_text.delete("1.0", tk.END)
            self.log_text.config(state=tk.DISABLED)
            self._update_stats()

    def save_logs(self):
        """로그 파일로 저장"""
        if not self.log_buffer:
            messagebox.showwarning("경고", "저장할 로그가 없습니다.")
            return

        # 파일 다이얼로그
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("Log files", "*.log"), ("All files", "*.*")],
            initialfile=f"phoneboard_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )

        if filename:
            try:
                with open(filename, "w", encoding="utf-8") as f:
                    for log in self.log_buffer:
                        f.write(log["full_text"] + "\n")
                messagebox.showinfo("성공", f"로그를 저장했습니다:\n{filename}")
            except Exception as e:
                messagebox.showerror("오류", f"로그 저장 실패:\n{str(e)}")

    def apply_filter(self):
        """레벨 필터 적용"""
        selected_level = self.filter_var.get()

        # Text 위젯 초기화
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)

        # 필터링된 로그 표시
        for log in self.log_buffer:
            if selected_level == "전체" or log["level"] == selected_level:
                self.log_text.insert(tk.END, log["full_text"] + "\n", log["level"])

        self.log_text.config(state=tk.DISABLED)

        # 자동 스크롤
        if self.auto_scroll:
            self.log_text.see(tk.END)

    def search_logs(self):
        """로그 검색"""
        search_term = self.search_var.get().strip()

        if not search_term:
            messagebox.showwarning("경고", "검색어를 입력하세요.")
            return

        # Text 위젯 초기화
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)

        # 검색어 포함 로그만 표시
        found_count = 0
        for log in self.log_buffer:
            if search_term.lower() in log["full_text"].lower():
                self.log_text.insert(tk.END, log["full_text"] + "\n", log["level"])
                found_count += 1

        self.log_text.config(state=tk.DISABLED)

        # 결과 표시
        if found_count == 0:
            messagebox.showinfo("검색 결과", "검색 결과가 없습니다.")
        else:
            self.stats_label.config(text=f"검색 결과: {found_count}개 발견")

    def toggle_auto_scroll(self):
        """자동 스크롤 토글"""
        self.auto_scroll = self.auto_scroll_var.get()

    def _update_stats(self):
        """통계 업데이트"""
        total = len(self.log_buffer)
        info_count = sum(1 for log in self.log_buffer if log["level"] == "INFO")
        warning_count = sum(1 for log in self.log_buffer if log["level"] == "WARNING")
        critical_count = sum(1 for log in self.log_buffer if log["level"] == "CRITICAL")
        error_count = sum(1 for log in self.log_buffer if log["level"] == "ERROR")

        self.stats_label.config(
            text=f"총 로그: {total} | INFO: {info_count} | WARNING: {warning_count} | CRITICAL: {critical_count} | ERROR: {error_count}"
        )

    def get_logs_by_level(self, level: str):
        """특정 레벨의 로그만 반환"""
        return [log for log in self.log_buffer if log["level"] == level]

    def get_logs_by_device(self, device_id: str):
        """특정 디바이스의 로그만 반환"""
        return [log for log in self.log_buffer if log.get("device_id") == device_id]