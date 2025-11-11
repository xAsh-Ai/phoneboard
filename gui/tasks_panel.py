"""
Task Management Panel
작업 파일 업로드 및 실행 관리

[2025-11-04 신규 생성]
- Excel/CSV 작업 파일 업로드
- 작업 미리보기 및 유효성 검증
- 작업 실행 제어
- 실시간 진행 상황 모니터링
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import List, Dict, Optional
import json
from pathlib import Path
from gui.dialogs import show_toast
from gui.constants import (
    ACTION_EMOJIS, STATUS_COLORS, TEXT_COLORS, BG_COLORS,
    get_button_style
)
from gui.components.colored_widgets import ColoredButton


class TasksPanel:
    """작업 관리 패널"""

    def __init__(self, parent, controller):
        self.parent = parent
        self.controller = controller
        self.frame = ttk.Frame(parent)

        # 작업 상태
        self.current_file_path = None
        self.loaded_tasks = []
        self.validation_results = None
        self.is_executing = False

        # Subscribe to event bus for automatic updates
        controller.event_bus.subscribe('task_file_loaded', self._on_task_file_loaded)
        controller.event_bus.subscribe('task_progress_updated', self._on_task_progress_updated)
        controller.event_bus.subscribe('task_execution_completed', self._on_task_execution_completed)

        self._create_ui()

    def _create_ui(self):
        """UI 생성"""
        # 4개의 주요 섹션 생성
        self._create_file_upload_section()
        self._create_task_preview_section()
        self._create_execution_control_section()
        self._create_progress_monitor_section()

    # ====================================================================
    # SECTION 1: 파일 업로드
    # ====================================================================

    def _create_file_upload_section(self):
        """파일 업로드 섹션"""
        section_frame = ttk.LabelFrame(
            self.frame,
            text=f"{ACTION_EMOJIS['upload']} 작업 파일 업로드",
            padding=(20, 15)
        )
        section_frame.pack(fill="x", padx=20, pady=(20, 10))

        # 파일 선택 영역
        file_frame = ttk.Frame(section_frame)
        file_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            file_frame,
            text="파일 경로:",
            font=("맑은 고딕", 9)
        ).pack(side="left", padx=(0, 10))

        self.file_path_var = tk.StringVar(value="선택된 파일 없음")
        self.file_path_label = ttk.Label(
            file_frame,
            textvariable=self.file_path_var,
            font=("맑은 고딕", 9),
            foreground=TEXT_COLORS['subtle']
        )
        self.file_path_label.pack(side="left", fill="x", expand=True)

        # 버튼 영역
        button_frame = ttk.Frame(section_frame)
        button_frame.pack(fill="x")

        self.select_file_btn = ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['upload']} 파일 선택",
            command=self._select_file,
            button_type="primary"
        )
        self.select_file_btn.pack(side="left", padx=(0, 10))

        self.validate_btn = ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['check']} 유효성 검사",
            command=self._validate_tasks,
            state="disabled",
            button_type="success"
        )
        self.validate_btn.pack(side="left", padx=(0, 10))

        # 파일 정보 표시
        self.file_info_label = ttk.Label(
            section_frame,
            text="",
            font=("맑은 고딕", 8),
            foreground=TEXT_COLORS['subtle']
        )
        self.file_info_label.pack(fill="x", pady=(10, 0))

    # ====================================================================
    # SECTION 2: 작업 미리보기
    # ====================================================================

    def _create_task_preview_section(self):
        """작업 미리보기 섹션"""
        section_frame = ttk.LabelFrame(
            self.frame,
            text=f"{ACTION_EMOJIS['view']} 작업 미리보기",
            padding=(20, 15)
        )
        section_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # 필터 및 요약 정보
        header_frame = ttk.Frame(section_frame)
        header_frame.pack(fill="x", pady=(0, 10))

        self.task_summary_label = ttk.Label(
            header_frame,
            text="총 작업: 0개 | 유효: 0개 | 오류: 0개",
            font=("맑은 고딕", 9, "bold")
        )
        self.task_summary_label.pack(side="left")

        # 작업 테이블
        table_frame = ttk.Frame(section_frame)
        table_frame.pack(fill="both", expand=True)

        # 스크롤바
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side="right", fill="y")

        # Treeview
        columns = ("번호", "상태", "동영상ID", "계정ID", "댓글", "모드")
        self.task_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            yscrollcommand=scrollbar.set,
            selectmode="browse"
        )
        scrollbar.config(command=self.task_tree.yview)
        self.task_tree.pack(fill="both", expand=True)

        # 컬럼 설정
        column_widths = {
            "번호": 50,
            "상태": 80,
            "동영상ID": 150,
            "계정ID": 120,
            "댓글": 200,
            "모드": 100
        }

        for col in columns:
            self.task_tree.heading(col, text=col)
            self.task_tree.column(col, width=column_widths.get(col, 100))

        # 상태 태그 설정
        self.task_tree.tag_configure("valid", foreground=STATUS_COLORS['success'])
        self.task_tree.tag_configure("error", foreground=STATUS_COLORS['error'])
        self.task_tree.tag_configure("pending", foreground=STATUS_COLORS['pending'])

    # ====================================================================
    # SECTION 3: 실행 제어
    # ====================================================================

    def _create_execution_control_section(self):
        """실행 제어 섹션"""
        section_frame = ttk.LabelFrame(
            self.frame,
            text=f"{ACTION_EMOJIS['run']} 실행 제어",
            padding=(20, 15)
        )
        section_frame.pack(fill="x", padx=20, pady=10)

        # 버튼 영역
        button_frame = ttk.Frame(section_frame)
        button_frame.pack()

        self.start_btn = ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['run']} 작업 시작",
            command=self._start_execution,
            state="disabled",
            button_type="primary",
            width=15
        )
        self.start_btn.pack(side="left", padx=5)

        self.stop_btn = ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['stop']} 중지",
            command=self._stop_execution,
            state="disabled",
            button_type="danger",
            width=15
        )
        self.stop_btn.pack(side="left", padx=5)

        self.pause_btn = ColoredButton(
            button_frame,
            text=f"{ACTION_EMOJIS['pause']} 일시정지",
            command=self._pause_execution,
            state="disabled",
            button_type="warning",
            width=15
        )
        self.pause_btn.pack(side="left", padx=5)

    # ====================================================================
    # SECTION 4: 진행 상황 모니터링
    # ====================================================================

    def _create_progress_monitor_section(self):
        """진행 상황 모니터링 섹션"""
        section_frame = ttk.LabelFrame(
            self.frame,
            text=f"{ACTION_EMOJIS['progress']} 진행 상황",
            padding=(20, 15)
        )
        section_frame.pack(fill="x", padx=20, pady=(10, 20))

        # 진행률 바
        progress_frame = ttk.Frame(section_frame)
        progress_frame.pack(fill="x", pady=(0, 10))

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            mode="determinate"
        )
        self.progress_bar.pack(fill="x")

        # 진행 상태 텍스트
        status_frame = ttk.Frame(section_frame)
        status_frame.pack(fill="x")

        self.progress_label = ttk.Label(
            status_frame,
            text="대기 중...",
            font=("맑은 고딕", 9)
        )
        self.progress_label.pack(side="left")

        self.progress_stats_label = ttk.Label(
            status_frame,
            text="완료: 0 / 0 (0.0%)",
            font=("맑은 고딕", 9),
            foreground=TEXT_COLORS['subtle']
        )
        self.progress_stats_label.pack(side="right")

    # ====================================================================
    # EVENT HANDLERS - 파일 업로드
    # ====================================================================

    def _select_file(self):
        """파일 선택 다이얼로그"""
        file_path = filedialog.askopenfilename(
            title="작업 파일 선택",
            filetypes=[
                ("Excel/CSV files", "*.xlsx *.xls *.csv"),
                ("All files", "*.*")
            ],
            initialdir="01_input"
        )

        if file_path:
            self.current_file_path = file_path
            self.file_path_var.set(file_path)
            self.validate_btn.config(state="normal")

            # 파일 정보 표시
            file_size = Path(file_path).stat().st_size
            self.file_info_label.config(
                text=f"파일 크기: {file_size:,} bytes | 확장자: {Path(file_path).suffix}"
            )

            show_toast(
                self.frame,
                f"파일 선택 완료: {Path(file_path).name}",
                notification_type="success"
            )

    def _validate_tasks(self):
        """작업 유효성 검사 - Phase 2 Updated"""
        if not self.current_file_path:
            messagebox.showwarning("경고", "먼저 파일을 선택하세요.")
            return

        try:
            # 1. 파일 유효성 검증
            self.validation_results = self.controller.validate_tasks(
                self.current_file_path
            )

            if not self.validation_results.get('success', False):
                # 검증 프로세스 자체가 실패 (파일 읽기 오류 등)
                error_msg = self.validation_results.get('errors', ['알 수 없는 오류'])[0]
                messagebox.showerror("검증 실패", f"파일 검증 중 오류 발생:\n\n{error_msg}")
                return

            # 2. 검증 결과 확인
            if self.validation_results["is_valid"]:
                # 유효한 파일 - 작업 로드
                load_result = self.controller.load_task_file(self.current_file_path)
                
                if load_result.get('success', False):
                    self.loaded_tasks = load_result['tasks']
                    self._populate_task_table()
                    self.start_btn.config(state="normal")
                    
                    # 경고가 있는 경우 표시
                    warnings = self.validation_results.get('warnings', [])
                    if warnings:
                        warning_msg = "\n".join(warnings)
                        show_toast(
                            self.frame,
                            f"⚠ 유효성 검사 통과 ({len(self.loaded_tasks)}개 작업)\n경고: {len(warnings)}개",
                            5000,
                            "warning"
                        )
                        # 상세 경고 메시지는 별도 다이얼로그로
                        messagebox.showinfo(
                            "경고 사항", 
                            f"작업 파일이 로드되었으나 다음 경고사항이 있습니다:\n\n{warning_msg}"
                        )
                    else:
                        show_toast(
                            self.frame,
                            f"✓ 유효성 검사 통과: {len(self.loaded_tasks)}개 작업",
                            notification_type="success"
                        )
                else:
                    # 로드 실패
                    error_msg = load_result.get('error', '알 수 없는 오류')
                    messagebox.showerror("로드 실패", f"작업 파일 로드 실패:\n\n{error_msg}")
                    
            else:
                # 유효하지 않은 파일 - 오류 목록 표시
                errors = self.validation_results.get("errors", [])
                warnings = self.validation_results.get("warnings", [])
                
                # 오류 메시지 구성
                error_msg_parts = []
                if errors:
                    error_msg_parts.append(f"=== 오류 ({len(errors)}개) ===")
                    error_msg_parts.extend([f"• {err}" for err in errors[:10]])  # 최대 10개만
                    if len(errors) > 10:
                        error_msg_parts.append(f"... 외 {len(errors) - 10}개 오류")
                
                if warnings:
                    error_msg_parts.append(f"\n=== 경고 ({len(warnings)}개) ===")
                    error_msg_parts.extend([f"• {warn}" for warn in warnings[:5]])  # 최대 5개만
                    if len(warnings) > 5:
                        error_msg_parts.append(f"... 외 {len(warnings) - 5}개 경고")
                
                full_msg = "\n".join(error_msg_parts)
                
                # 스크롤 가능한 다이얼로그로 표시
                dialog = tk.Toplevel(self.frame)
                dialog.title("작업 파일 검증 실패")
                dialog.geometry("600x400")
                
                # 헤더
                header_label = ttk.Label(
                    dialog, 
                    text=f"작업 파일에 {len(errors)}개의 오류가 발견되었습니다.",
                    font=("맑은 고딕", 11, "bold")
                )
                header_label.pack(pady=10, padx=10)
                
                # 스크롤 가능한 텍스트 영역
                text_frame = ttk.Frame(dialog)
                text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
                
                scrollbar = ttk.Scrollbar(text_frame)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                
                text_widget = tk.Text(
                    text_frame, 
                    wrap=tk.WORD,
                    yscrollcommand=scrollbar.set,
                    font=("맑은 고딕", 9)
                )
                text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                scrollbar.config(command=text_widget.yview)
                
                # 오류 내용 삽입
                text_widget.insert("1.0", full_msg)
                text_widget.config(state=tk.DISABLED)  # 읽기 전용
                
                # 닫기 버튼
                close_btn = ttk.Button(
                    dialog, 
                    text="닫기",
                    command=dialog.destroy
                )
                close_btn.pack(pady=10)
                
                # 토스트 알림
                show_toast(
                    self.frame,
                    f"✗ 검증 실패: {len(errors)}개 오류",
                    notification_type="error"
                )

        except Exception as e:
            messagebox.showerror("오류", f"파일 검증 중 오류 발생:\n{str(e)}")

    def _populate_task_table(self):
        """작업 테이블 채우기"""
        # 기존 항목 제거
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)

        # 작업 추가
        valid_count = 0
        error_count = 0

        for idx, task in enumerate(self.loaded_tasks, 1):
            status = task.get("status", "pending")
            if status == "valid":
                valid_count += 1
                tag = "valid"
                status_text = "✓ 유효"
            elif status == "error":
                error_count += 1
                tag = "error"
                status_text = "✗ 오류"
            else:
                tag = "pending"
                status_text = "⏳ 대기"

            values = (
                idx,
                status_text,
                task.get("videoId", ""),
                task.get("accountId", ""),
                task.get("comment", "")[:30] + "...",  # 댓글 미리보기
                task.get("replyMode", "")
            )

            self.task_tree.insert("", "end", values=values, tags=(tag,))

        # 요약 정보 업데이트
        total = len(self.loaded_tasks)
        self.task_summary_label.config(
            text=f"총 작업: {total}개 | 유효: {valid_count}개 | 오류: {error_count}개"
        )

    # ====================================================================
    # EVENT HANDLERS - 실행 제어
    # ====================================================================

    def _start_execution(self):
        """작업 실행 시작"""
        if not self.loaded_tasks:
            messagebox.showwarning("경고", "실행할 작업이 없습니다.")
            return

        confirm = messagebox.askyesno(
            "확인",
            f"{len(self.loaded_tasks)}개의 작업을 시작하시겠습니까?"
        )

        if confirm:
            self.is_executing = True
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.pause_btn.config(state="normal")

            # 컨트롤러를 통해 작업 실행
            self.controller.start_task_execution(self.loaded_tasks)

            show_toast(self.frame, "작업 실행 시작", notification_type="info")

    def _stop_execution(self):
        """작업 실행 중지 - Phase 3 Implementation"""
        if self.controller.stop_task_execution():
            self.is_executing = False
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
            self.pause_btn.config(state="disabled")
            show_toast(self.frame, "작업 실행 중지됨", notification_type="warning")

    def _pause_execution(self):
        """작업 일시정지/재개 - Phase 3 Implementation"""
        progress = self.controller.get_task_progress()
        is_paused = progress.get('is_paused', False)
        
        if is_paused:
            # Resume
            if self.controller.resume_task_execution():
                self.pause_btn.config(text="⏸ 일시정지")
                show_toast(self.frame, "작업 재개됨", notification_type="info")
        else:
            # Pause
            if self.controller.pause_task_execution():
                self.pause_btn.config(text="▶ 재개")
                show_toast(self.frame, "작업 일시정지됨", notification_type="info")

    def _reset_execution_ui(self):
        """실행 UI 초기화"""
        self.start_btn.config(state="normal" if self.loaded_tasks else "disabled")
        self.stop_btn.config(state="disabled")
        self.pause_btn.config(state="disabled")
        self.progress_var.set(0)
        self.progress_label.config(text="대기 중...")
        self.progress_stats_label.config(text="완료: 0 / 0 (0.0%)")

    # ====================================================================
    # EVENT BUS HANDLERS
    # ====================================================================

    def _on_task_file_loaded(self, event_data):
        """파일 로드 이벤트 처리"""
        self.loaded_tasks = event_data.get("tasks", [])
        self._populate_task_table()

    def _on_task_progress_updated(self, event_data):
        """진행 상황 업데이트 이벤트 처리 - Phase 3 Enhanced"""
        try:
            progress = event_data.get("progress", {})
            task_index = event_data.get("task_index", -1)
            task_status = event_data.get("status", "")
            
            total = progress.get("total", 0)
            completed = progress.get("completed", 0)
            failed = progress.get("failed", 0)
            in_progress = progress.get("in_progress", 0)
            
            if total > 0:
                # Update progress bar
                progress_percent = progress.get("progress_percent", 0)
                self.progress_var.set(progress_percent)
                
                # Update progress label
                if in_progress > 0:
                    current_task = progress.get("current_task")
                    if current_task:
                        video_url = current_task.get("videoUrl", "N/A")
                        self.progress_label.config(text=f"진행 중: {video_url}")
                else:
                    self.progress_label.config(text="대기 중...")
                
                # Update stats label
                self.progress_stats_label.config(
                    text=f"완료: {completed} | 실패: {failed} | 전체: {total} ({progress_percent:.1f}%)"
                )
                
                # Update task status in table
                if task_index >= 0 and task_index < len(self.loaded_tasks):
                    task = self.loaded_tasks[task_index]
                    task['status'] = task_status
                    
                    # Update treeview item
                    for item_id in self.task_tree.get_children():
                        values = self.task_tree.item(item_id)['values']
                        if values and str(values[0]) == str(task.get('id')):
                            # Update status column (index 5)
                            status_emoji = {
                                'pending': '⏳',
                                'running': '🔄',
                                'success': '✓',
                                'failed': '✗'
                            }.get(task_status, '❓')
                            
                            updated_values = list(values)
                            if len(updated_values) > 5:
                                updated_values[5] = status_emoji
                                self.task_tree.item(item_id, values=updated_values)
                            break
                
        except Exception as e:
            print(f"Progress update error: {e}")

    def _on_task_execution_completed(self, event_data):
        """작업 실행 완료 이벤트 처리 - Phase 3 Enhanced"""
        total = event_data.get("total", 0)
        completed = event_data.get("completed", 0)
        failed = event_data.get("failed", 0)
        duration = event_data.get("duration", 0)
        
        # Reset UI state
        self._reset_execution_ui()
        
        # Generate report
        report = self.controller.generate_execution_report()
        
        if report.get('success'):
            summary = report.get('summary', {})
            success_rate = summary.get('success_rate', 0)
            
            # Show completion dialog with report
            completion_msg = (
                f"=== 작업 실행 완료 ===\n\n"
                f"총 작업: {total}개\n"
                f"성공: {completed}개\n"
                f"실패: {failed}개\n"
                f"성공률: {success_rate:.1f}%\n"
                f"소요시간: {duration:.1f}초\n"
                f"평균 작업 시간: {summary.get('avg_task_time', 0):.1f}초"
            )
            
            messagebox.showinfo("실행 완료", completion_msg)
            show_toast(self.frame, f"✓ 작업 완료: {completed}/{total} 성공", notification_type="success")
        else:
            show_toast(self.frame, "작업 실행 완료", notification_type="info")

    # ====================================================================
    # PUBLIC METHODS
    # ====================================================================

    def refresh(self):
        """패널 새로고침"""
        if self.current_file_path:
            self._validate_tasks()
