"""
YouTube Login Panel
Google 계정 로그인 및 상태 관리 패널

Features:
- Natural Google login flow (www.google.com → Sign In)
- Bot detection evasion (5-step process)
- Device-account assignment
- Real-time login status monitoring
- Screenshot viewer for debugging
- Retry failed logins
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import List, Dict, Optional, Callable
from pathlib import Path
from datetime import datetime
import json
import threading

from gui.dialogs import show_toast


class YouTubeLoginPanel:
    """YouTube Google 로그인 패널"""

    def __init__(self, parent, controller):
        self.parent = parent
        self.controller = controller
        self.frame = ttk.Frame(parent)

        # 로그인 상태 캐시
        self.login_states = {}  # device_id -> status_dict

        # 선택된 디바이스들
        self.selected_devices = set()

        # 🆕 Subscribe to event bus for automatic updates
        controller.event_bus.subscribe('account_login_started', self._on_account_login_started)
        controller.event_bus.subscribe('account_login_completed', self._on_account_login_completed)
        controller.event_bus.subscribe('account_pool_changed', self._on_account_pool_changed)
        controller.event_bus.subscribe('devices_refreshed', self._on_devices_refreshed)

        self._create_ui()
        self._load_accounts()

    def _create_ui(self):
        """UI 생성"""
        # 상단: 계정 관리 섹션
        self._create_account_management_section()

        # 중간: 디바이스-계정 할당 섹션
        self._create_device_assignment_section()

        # 하단: 로그인 제어 섹션
        self._create_login_control_section()

    def _create_account_management_section(self):
        """계정 관리 섹션"""
        account_frame = ttk.LabelFrame(
            self.frame,
            text="Google 계정 관리",
            padding=10
        )
        account_frame.pack(fill=tk.X, padx=10, pady=5)

        # 버튼들
        button_frame = ttk.Frame(account_frame)
        button_frame.pack(fill=tk.X)

        ttk.Button(
            button_frame,
            text="➕ 계정 추가",
            command=self.add_account
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            button_frame,
            text="✏️ 계정 수정",
            command=self.edit_account
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            button_frame,
            text="🗑️ 계정 삭제",
            command=self.delete_account
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            button_frame,
            text="📄 JSON 열기",
            command=self.open_json_editor
        ).pack(side=tk.LEFT, padx=2)

        # 계정 목록 (간단한 리스트)
        list_frame = ttk.Frame(account_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        ttk.Label(list_frame, text="등록된 계정:").pack(anchor=tk.W)

        self.account_listbox = tk.Listbox(list_frame, height=4)
        self.account_listbox.pack(fill=tk.BOTH, expand=True, pady=2)

        scrollbar = ttk.Scrollbar(
            list_frame,
            orient=tk.VERTICAL,
            command=self.account_listbox.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.account_listbox.config(yscrollcommand=scrollbar.set)

    def _create_device_assignment_section(self):
        """디바이스-계정 할당 섹션"""
        assignment_frame = ttk.LabelFrame(
            self.frame,
            text="디바이스별 로그인 상태",
            padding=10
        )
        assignment_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 상단 버튼
        button_frame = ttk.Frame(assignment_frame)
        button_frame.pack(fill=tk.X, pady=(0, 5))

        ttk.Button(
            button_frame,
            text="🔗 계정 할당",
            command=self.assign_account_to_selected
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            button_frame,
            text="🔄 새로고침",
            command=self.refresh_device_list
        ).pack(side=tk.LEFT, padx=2)

        # 디바이스 TreeView
        tree_frame = ttk.Frame(assignment_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("device", "account", "status", "last_login", "step")
        self.device_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="extended",
            height=10
        )

        # 컬럼 설정
        self.device_tree.heading("device", text="디바이스 ID")
        self.device_tree.heading("account", text="할당된 계정")
        self.device_tree.heading("status", text="상태")
        self.device_tree.heading("last_login", text="마지막 로그인")
        self.device_tree.heading("step", text="진행 단계")

        self.device_tree.column("device", width=150)
        self.device_tree.column("account", width=200)
        self.device_tree.column("status", width=100)
        self.device_tree.column("last_login", width=150)
        self.device_tree.column("step", width=200)

        self.device_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 스크롤바
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient=tk.VERTICAL,
            command=self.device_tree.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.device_tree.config(yscrollcommand=scrollbar.set)

        # 더블클릭 이벤트
        self.device_tree.bind("<Double-1>", self.on_device_double_click)

    def _create_login_control_section(self):
        """로그인 제어 섹션"""
        control_frame = ttk.LabelFrame(
            self.frame,
            text="로그인 제어",
            padding=10
        )
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        # 버튼들을 2행으로 배치
        row1 = ttk.Frame(control_frame)
        row1.pack(fill=tk.X, pady=2)

        ttk.Button(
            row1,
            text="▶️ 로그인 시작",
            command=self.start_login_selected,
            width=20
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            row1,
            text="⏸️ 로그인 중지",
            command=self.stop_login_selected,
            width=20
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            row1,
            text="🔄 재시도",
            command=self.retry_failed_logins,
            width=20
        ).pack(side=tk.LEFT, padx=2)

        row2 = ttk.Frame(control_frame)
        row2.pack(fill=tk.X, pady=2)

        ttk.Button(
            row2,
            text="📸 스크린샷 보기",
            command=self.view_screenshots,
            width=20
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            row2,
            text="📋 로그 보기",
            command=self.view_logs,
            width=20
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            row2,
            text="🧹 상태 초기화",
            command=self.reset_status,
            width=20
        ).pack(side=tk.LEFT, padx=2)

    # ========================================
    # Account Management Methods
    # ========================================

    def _load_accounts(self):
        """계정 목록 로드"""
        try:
            accounts = self.controller.load_google_accounts()
            self.account_listbox.delete(0, tk.END)

            for acc in accounts:
                display_text = f"{acc.get('email', 'Unknown')} ({acc.get('id', 'N/A')})"
                self.account_listbox.insert(tk.END, display_text)

        except Exception as e:
            messagebox.showerror("오류", f"계정 로드 실패: {e}")

    def add_account(self):
        """계정 추가 다이얼로그"""
        dialog = tk.Toplevel(self.frame)
        dialog.title("Google 계정 추가")
        dialog.geometry("400x350")
        dialog.transient(self.frame)
        dialog.grab_set()

        # 입력 필드들
        ttk.Label(dialog, text="이메일:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        email_entry = ttk.Entry(dialog, width=30)
        email_entry.grid(row=0, column=1, padx=10, pady=5)

        ttk.Label(dialog, text="비밀번호:").grid(row=1, column=0, sticky=tk.W, padx=10, pady=5)
        password_entry = ttk.Entry(dialog, width=30, show="*")
        password_entry.grid(row=1, column=1, padx=10, pady=5)

        ttk.Label(dialog, text="복구 이메일 (선택):").grid(row=2, column=0, sticky=tk.W, padx=10, pady=5)
        recovery_entry = ttk.Entry(dialog, width=30)
        recovery_entry.grid(row=2, column=1, padx=10, pady=5)

        ttk.Label(dialog, text="전화번호 (선택):").grid(row=3, column=0, sticky=tk.W, padx=10, pady=5)
        phone_entry = ttk.Entry(dialog, width=30)
        phone_entry.grid(row=3, column=1, padx=10, pady=5)

        ttk.Label(dialog, text="메모:").grid(row=4, column=0, sticky=tk.W, padx=10, pady=5)
        notes_entry = ttk.Entry(dialog, width=30)
        notes_entry.grid(row=4, column=1, padx=10, pady=5)

        def save_account():
            email = email_entry.get().strip()
            password = password_entry.get().strip()

            if not email or not password:
                messagebox.showerror("오류", "이메일과 비밀번호는 필수입니다.")
                return

            account_data = {
                "email": email,
                "password": password,
                "recovery_email": recovery_entry.get().strip() or None,
                "phone": phone_entry.get().strip() or None,
                "notes": notes_entry.get().strip() or ""
            }

            try:
                self.controller.add_google_account(account_data)
                self._load_accounts()
                dialog.destroy()
                show_toast(self.frame, "계정이 추가되었습니다.", notification_type="success")
            except Exception as e:
                messagebox.showerror("오류", f"계정 추가 실패: {e}")

        # 버튼들
        button_frame = ttk.Frame(dialog)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)

        ttk.Button(button_frame, text="저장", command=save_account, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="취소", command=dialog.destroy, width=10).pack(side=tk.LEFT, padx=5)

    def edit_account(self):
        """계정 수정"""
        selection = self.account_listbox.curselection()
        if not selection:
            messagebox.showwarning("경고", "수정할 계정을 선택하세요.")
            return

        # TODO: Implement edit dialog
        messagebox.showinfo("알림", "계정 수정 기능은 개발 중입니다.\n현재는 JSON 파일을 직접 수정해주세요.")

    def delete_account(self):
        """계정 삭제"""
        selection = self.account_listbox.curselection()
        if not selection:
            messagebox.showwarning("경고", "삭제할 계정을 선택하세요.")
            return

        if messagebox.askyesno("확인", "선택한 계정을 삭제하시겠습니까?"):
            # TODO: Implement delete
            show_toast(self.frame, "계정 삭제 기능은 개발 중입니다.", notification_type="warning")

    def open_json_editor(self):
        """JSON 파일 열기"""
        json_path = Path("config/google_accounts.json")
        if not json_path.exists():
            messagebox.showerror("오류", f"파일을 찾을 수 없습니다: {json_path}")
            return

        # 파일 열기 (시스템 기본 에디터)
        import subprocess
        import sys

        try:
            if sys.platform == "win32":
                subprocess.Popen(["notepad.exe", str(json_path)])
            else:
                subprocess.Popen(["xdg-open", str(json_path)])

            show_toast(self.frame, "JSON 파일을 열었습니다.", notification_type="success")
        except Exception as e:
            messagebox.showerror("오류", f"파일 열기 실패: {e}")

    # ========================================
    # Device Assignment Methods
    # ========================================

    def refresh_device_list(self):
        """디바이스 목록 새로고침"""
        try:
            devices = self.controller.get_devices()
            accounts = self.controller.load_google_accounts()

            # TreeView 초기화
            for item in self.device_tree.get_children():
                self.device_tree.delete(item)

            # 디바이스별로 행 추가
            for device in devices:
                device_id = device.get("device_id", "Unknown")

                # 할당된 계정 찾기
                assigned_account = next(
                    (acc for acc in accounts if acc.get("assigned_device") == device_id),
                    None
                )

                account_email = assigned_account.get("email", "미할당") if assigned_account else "미할당"
                status = assigned_account.get("login_status", "N/A") if assigned_account else "N/A"
                last_login = assigned_account.get("last_login", "없음") if assigned_account else "없음"
                step = self.login_states.get(device_id, {}).get("current_step", "대기중")

                self.device_tree.insert(
                    "",
                    tk.END,
                    values=(device_id, account_email, status, last_login, step)
                )

        except Exception as e:
            messagebox.showerror("오류", f"디바이스 목록 로드 실패: {e}")

    def assign_account_to_selected(self):
        """선택된 디바이스에 계정 할당"""
        selection = self.device_tree.selection()
        if not selection:
            messagebox.showwarning("경고", "계정을 할당할 디바이스를 선택하세요.")
            return

        # 계정 선택 다이얼로그
        dialog = tk.Toplevel(self.frame)
        dialog.title("계정 선택")
        dialog.geometry("400x300")
        dialog.transient(self.frame)
        dialog.grab_set()

        ttk.Label(dialog, text="할당할 계정을 선택하세요:").pack(pady=10)

        account_listbox = tk.Listbox(dialog, height=10)
        account_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        accounts = self.controller.load_google_accounts()
        for acc in accounts:
            account_listbox.insert(tk.END, acc.get("email", "Unknown"))

        def assign():
            acc_selection = account_listbox.curselection()
            if not acc_selection:
                messagebox.showwarning("경고", "계정을 선택하세요.")
                return

            selected_account = accounts[acc_selection[0]]

            # 선택된 모든 디바이스에 할당
            for item in selection:
                device_id = self.device_tree.item(item)["values"][0]
                try:
                    self.controller.assign_account_to_device(device_id, selected_account["id"])
                except Exception as e:
                    messagebox.showerror("오류", f"계정 할당 실패 ({device_id}): {e}")

            dialog.destroy()
            self.refresh_device_list()
            show_toast(self.frame, f"{len(selection)}개 디바이스에 계정이 할당되었습니다.", notification_type="success")

        ttk.Button(dialog, text="할당", command=assign).pack(pady=10)

    def on_device_double_click(self, event):
        """디바이스 더블클릭 - 상세 정보 표시"""
        selection = self.device_tree.selection()
        if not selection:
            return

        device_id = self.device_tree.item(selection[0])["values"][0]

        # TODO: Show detailed device info dialog
        messagebox.showinfo("디바이스 정보", f"디바이스 ID: {device_id}\n\n상세 정보 표시 기능은 개발 중입니다.")

    # ========================================
    # Login Control Methods
    # ========================================

    def start_login_selected(self):
        """선택된 디바이스 로그인 시작"""
        selection = self.device_tree.selection()
        if not selection:
            messagebox.showwarning("경고", "로그인할 디바이스를 선택하세요.")
            return

        device_ids = [self.device_tree.item(item)["values"][0] for item in selection]

        # 각 디바이스에 대해 로그인 시작 (비동기)
        for device_id in device_ids:
            threading.Thread(
                target=self._execute_login,
                args=(device_id,),
                daemon=True
            ).start()

        show_toast(self.frame, f"{len(device_ids)}개 디바이스 로그인을 시작합니다.", notification_type="info")

    def _execute_login(self, device_id: str):
        """실제 로그인 실행 (계정 회전 지원)"""
        try:
            # 로그인 상태 초기화
            self.login_states[device_id] = {
                "status": "in_progress",
                "current_step": "🔄 계정 선택 중...",
                "progress": 0,
                "account_used": None,
                "accounts_tried": []
            }
            
            # Controller를 통해 로그인 실행 (with retry orchestrator)
            success = self.controller.initiate_google_login(
                device_id,
                callback=lambda step, progress: self._update_login_progress(device_id, step, progress)
            )
            
            # 최종 결과 업데이트
            if success:
                self.login_states[device_id]["status"] = "success"
                self.login_states[device_id]["current_step"] = "✅ 로그인 성공 → YouTube 접속 완료"
                self.login_states[device_id]["progress"] = 100
            else:
                self.login_states[device_id]["status"] = "failed"
                self.login_states[device_id]["current_step"] = "❌ 로그인 실패 (모든 계정 시도 완료)"
                self.login_states[device_id]["progress"] = 0
            
            # UI 새로고침
            self.frame.after(0, self.refresh_device_list)
        
        except Exception as e:
            self.login_states[device_id] = {
                "status": "error",
                "current_step": f"❌ 오류: {str(e)}",
                "progress": 0,
                "account_used": None,
                "accounts_tried": []
            }
            self.frame.after(0, self.refresh_device_list)

    def _update_login_progress(self, device_id: str, step: str, progress: int):
        """로그인 진행 상태 업데이트"""
        if device_id in self.login_states:
            self.login_states[device_id]["current_step"] = step
            self.login_states[device_id]["progress"] = progress

            # UI 업데이트 (메인 스레드에서)
            self.frame.after(0, self.refresh_device_list)

    def stop_login_selected(self):
        """선택된 디바이스 로그인 중지"""
        # TODO: Implement login cancellation
        messagebox.showinfo("알림", "로그인 중지 기능은 개발 중입니다.")

    def retry_failed_logins(self):
        """실패한 로그인 재시도"""
        failed_devices = [
            device_id for device_id, state in self.login_states.items()
            if state.get("status") in ["failed", "error"]
        ]

        if not failed_devices:
            messagebox.showinfo("알림", "재시도할 실패한 로그인이 없습니다.")
            return

        if messagebox.askyesno("확인", f"{len(failed_devices)}개의 실패한 로그인을 재시도하시겠습니까?"):
            for device_id in failed_devices:
                threading.Thread(
                    target=self._execute_login,
                    args=(device_id,),
                    daemon=True
                ).start()

            show_toast(self.frame, f"{len(failed_devices)}개 디바이스 로그인 재시도를 시작합니다.", notification_type="info")

    def view_screenshots(self):
        """선택된 디바이스의 스크린샷 보기"""
        selection = self.device_tree.selection()
        if not selection:
            messagebox.showwarning("경고", "디바이스를 선택하세요.")
            return

        device_id = self.device_tree.item(selection[0])["values"][0]

        try:
            screenshots = self.controller.get_login_screenshots(device_id)

            if not screenshots:
                messagebox.showinfo("알림", "스크린샷이 없습니다.")
                return

            # 스크린샷 뷰어 다이얼로그
            self._show_screenshot_viewer(device_id, screenshots)

        except Exception as e:
            messagebox.showerror("오류", f"스크린샷 로드 실패: {e}")

    def _show_screenshot_viewer(self, device_id: str, screenshots: List[Path]):
        """스크린샷 뷰어 다이얼로그"""
        dialog = tk.Toplevel(self.frame)
        dialog.title(f"스크린샷 - {device_id}")
        dialog.geometry("800x600")

        ttk.Label(dialog, text=f"총 {len(screenshots)}개의 스크린샷").pack(pady=5)

        # 스크린샷 리스트
        listbox = tk.Listbox(dialog, height=20)
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        for screenshot in screenshots:
            listbox.insert(tk.END, screenshot.name)

        def open_selected():
            selection = listbox.curselection()
            if selection:
                screenshot_path = screenshots[selection[0]]
                import subprocess
                import sys

                try:
                    if sys.platform == "win32":
                        subprocess.Popen(["explorer", str(screenshot_path)])
                    else:
                        subprocess.Popen(["xdg-open", str(screenshot_path)])
                except Exception as e:
                    messagebox.showerror("오류", f"파일 열기 실패: {e}")

        ttk.Button(dialog, text="선택한 파일 열기", command=open_selected).pack(pady=5)

    def view_logs(self):
        """로그 보기"""
        # TODO: Show logs in dialog or open log file
        messagebox.showinfo("알림", "로그 보기 기능은 개발 중입니다.\n로그 탭을 이용해주세요.")

    def reset_status(self):
        """상태 초기화"""
        if messagebox.askyesno("확인", "모든 로그인 상태를 초기화하시겠습니까?"):
            self.login_states.clear()
            self.refresh_device_list()
            show_toast(self.frame, "상태가 초기화되었습니다.", notification_type="success")

    def refresh(self):
        """패널 전체 새로고침"""
        self._load_accounts()
        self.refresh_device_list()

    # 🆕 Event Handlers (Event Bus Integration)

    def _on_account_login_started(self, device_id, account_email):
        """
        Event handler: Update UI when login process starts.
        
        Triggered by: controller.event_bus.emit('account_login_started', device_id, email)
        """
        self.login_states[device_id] = {'status': 'in_progress', 'account': account_email}
        self._update_login_progress(device_id, "로그인 시작...")

    def _on_account_login_completed(self, device_id, success, message):
        """
        Event handler: Update UI when login completes.
        
        Triggered by: controller.event_bus.emit('account_login_completed', device_id, success, message)
        """
        self.login_states[device_id] = {
            'status': 'success' if success else 'failed',
            'message': message
        }
        self._update_login_progress(device_id, message)

    def _on_account_pool_changed(self):
        """
        Event handler: Reload accounts when pool changes.
        
        Triggered by: controller.event_bus.emit('account_pool_changed')
        Benefit: Automatic refresh when accounts are added/removed
        """
        self._load_accounts()

    def _on_devices_refreshed(self, devices):
        """
        Event handler: Refresh device assignment list.
        
        Triggered by: controller.event_bus.emit('devices_refreshed', devices)
        """
        self.refresh_device_list()
