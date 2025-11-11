"""
PhoneBoard First-Run Wizard

Enhanced first-run experience that guides users through:
1. System dependency checks (안드로이드 연결, Python packages)
2. 안드로이드 연결 프로그램 설치 안내
3. Device connectivity test
4. Initial configuration setup

Week 1 Day 5-6: First-run wizard enhancement
"""

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
import os
import json
import shutil
import webbrowser
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Callable


class FirstRunWizard:
    """Enhanced first-run wizard with system checks and guided setup"""

    def __init__(self, parent):
        self.parent = parent
        self.dialog = None
        self.current_step = 0
        self.max_steps = 5

        # Check results
        self.checks = {
            "adb_installed": False,
            "adb_path": None,
            "devices_connected": False,
            "device_count": 0,
            "config_created": False,
            "python_packages": False
        }

        # Setup steps
        self.steps = [
            {
                "title": "PhoneBoard 시작하기",
                "description": "PhoneBoard를 처음 사용하시는군요! 😊\n\n몇 가지 설정을 함께 진행하겠습니다.\n이 과정은 약 2-3분 정도 소요됩니다.",
                "action": self._welcome_step,
                "icon": "👋"
            },
            {
                "title": "시스템 점검",
                "description": "필요한 프로그램이 설치되어 있는지 확인합니다...",
                "action": self._check_dependencies,
                "icon": "🔍"
            },
            {
                "title": "안드로이드 연결 설정",
                "description": "핸드폰과 통신하기 위한 안드로이드 연결 프로그램을 설정합니다...",
                "action": self._setup_adb,
                "icon": "📱"
            },
            {
                "title": "디바이스 연결 테스트",
                "description": "연결된 Android 디바이스를 찾습니다...",
                "action": self._test_devices,
                "icon": "🔌"
            },
            {
                "title": "초기 설정 완료",
                "description": "모든 설정이 완료되었습니다! 🎉\n\nPhoneBoard를 사용할 준비가 되었습니다.",
                "action": self._completion_step,
                "icon": "✅"
            }
        ]

        self._create_wizard()

    def _create_wizard(self):
        """Create wizard dialog window"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("PhoneBoard 초기 설정")
        self.dialog.geometry("600x500")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()

        # Make window centered
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (500 // 2)
        self.dialog.geometry(f"600x500+{x}+{y}")

        # Main container
        main_frame = ttk.Frame(self.dialog, padding=30)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Progress indicator at top
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 20))

        self.progress_var = tk.IntVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=self.max_steps,
            length=540,
            mode='determinate'
        )
        self.progress_bar.pack(fill=tk.X)

        self.progress_label = ttk.Label(
            progress_frame,
            text=f"1 / {self.max_steps} 단계",
            font=("맑은 고딕", 9)
        )
        self.progress_label.pack(pady=(5, 0))

        # Content area
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=20)

        # Icon and title
        header_frame = ttk.Frame(content_frame)
        header_frame.pack(fill=tk.X, pady=(0, 15))

        self.icon_label = ttk.Label(
            header_frame,
            text="👋",
            font=("맑은 고딕", 36)
        )
        self.icon_label.pack(pady=(0, 10))

        self.title_label = ttk.Label(
            header_frame,
            text="PhoneBoard 시작하기",
            font=("맑은 고딕", 16, "bold")
        )
        self.title_label.pack()

        # Description text
        self.desc_label = ttk.Label(
            content_frame,
            text="",
            wraplength=500,
            justify=tk.CENTER,
            font=("맑은 고딕", 10)
        )
        self.desc_label.pack(pady=20)

        # Status/details area (hidden by default)
        self.details_frame = ttk.LabelFrame(content_frame, text="상세 정보", padding=10)
        self.details_text = tk.Text(
            self.details_frame,
            height=8,
            width=60,
            wrap=tk.WORD,
            font=("맑은 고딕", 9),
            state=tk.DISABLED
        )
        self.details_text.pack(fill=tk.BOTH, expand=True)

        # Navigation buttons
        nav_frame = ttk.Frame(main_frame)
        nav_frame.pack(fill=tk.X, pady=(20, 0))

        self.back_btn = ttk.Button(
            nav_frame,
            text="← 이전",
            command=self._previous_step,
            state=tk.DISABLED,
            width=12
        )
        self.back_btn.pack(side=tk.LEFT)

        self.cancel_btn = ttk.Button(
            nav_frame,
            text="취소",
            command=self._cancel_wizard,
            width=12
        )
        self.cancel_btn.pack(side=tk.LEFT, padx=10)

        self.next_btn = ttk.Button(
            nav_frame,
            text="다음 →",
            command=self._next_step,
            width=12
        )
        self.next_btn.pack(side=tk.RIGHT)

        # Show first step
        self._show_step(0)

    def _show_step(self, step_index: int):
        """Display a specific wizard step"""
        if step_index < 0 or step_index >= len(self.steps):
            return

        self.current_step = step_index
        step = self.steps[step_index]

        # Update progress
        self.progress_var.set(step_index + 1)
        self.progress_label.config(text=f"{step_index + 1} / {self.max_steps} 단계")

        # Update content
        self.icon_label.config(text=step["icon"])
        self.title_label.config(text=step["title"])
        self.desc_label.config(text=step["description"])

        # Update navigation buttons
        self.back_btn.config(state=tk.NORMAL if step_index > 0 else tk.DISABLED)

        if step_index == len(self.steps) - 1:
            self.next_btn.config(text="완료", command=self._finish_wizard)
        else:
            self.next_btn.config(text="다음 →", command=self._next_step)

        # Hide details by default
        self.details_frame.pack_forget()

        # Execute step action
        if step["action"]:
            step["action"]()

    def _welcome_step(self):
        """Welcome and introduction step"""
        pass  # Just show the welcome message

    def _check_dependencies(self):
        """Check system dependencies"""
        self._show_details()
        self._add_detail("시스템 점검을 시작합니다...\n")

        # Check Python version
        python_version = sys.version.split()[0]
        self._add_detail(f"✓ Python 버전: {python_version}\n")

        # Check 안드로이드 연결
        adb_path = self._find_adb()
        if adb_path:
            self.checks["adb_installed"] = True
            self.checks["adb_path"] = adb_path
            self._add_detail(f"✓ 안드로이드 연결 발견: {adb_path}\n", "success")

            # Test 안드로이드 연결 version
            try:
                result = subprocess.run(
                    [adb_path, "version"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                )
                version_line = result.stdout.split('\n')[0]
                self._add_detail(f"  {version_line}\n")
            except:
                pass
        else:
            self.checks["adb_installed"] = False
            self._add_detail("✗ 안드로이드 연결을 찾을 수 없습니다\n", "error")
            self._add_detail("  다음 단계에서 안드로이드 연결 프로그램을 설치합니다.\n")

        # Check required packages
        self._add_detail("\nPython 패키지 확인 중...\n")
        required_packages = ["openpyxl", "pandas"]
        all_installed = True

        for package in required_packages:
            try:
                __import__(package)
                self._add_detail(f"✓ {package}\n", "success")
            except ImportError:
                self._add_detail(f"✗ {package} (미설치)\n", "error")
                all_installed = False

        self.checks["python_packages"] = all_installed

        self._add_detail("\n점검 완료!\n", "success")

    def _setup_adb(self):
        """Setup 안드로이드 연결 if not installed"""
        self._show_details()

        if self.checks["adb_installed"]:
            self._add_detail("안드로이드 연결 프로그램이 이미 설치되어 있습니다.\n", "success")
            self._add_detail(f"경로: {self.checks['adb_path']}\n")
            self._add_detail("\n다음 단계로 진행할 수 있습니다.\n")
        else:
            self._add_detail("안드로이드 연결 프로그램이 설치되지 않았습니다.\n\n", "error")
            self._add_detail("안드로이드 연결 프로그램 설치 방법:\n\n")
            self._add_detail("1. [자동 다운로드 페이지 열기] 버튼 클릭\n")
            self._add_detail("2. 'platform-tools' 다운로드\n")
            self._add_detail("3. 압축 해제 후 PATH에 추가\n")
            self._add_detail("4. PhoneBoard 재시작\n\n")

            # Add download button
            download_btn = ttk.Button(
                self.details_frame,
                text="🔗 안드로이드 연결 다운로드 페이지 열기",
                command=lambda: webbrowser.open("https://developer.android.com/tools/releases/platform-tools")
            )
            download_btn.pack(pady=10)

            self._add_detail("또는 Laixi가 설치되어 있다면 자동으로 감지됩니다.\n")

    def _test_devices(self):
        """Test device connectivity"""
        self._show_details()

        if not self.checks["adb_installed"]:
            self._add_detail("안드로이드 연결 프로그램이 설치되지 않아 디바이스를 확인할 수 없습니다.\n", "error")
            self._add_detail("\n이전 단계로 돌아가 안드로이드 연결 프로그램을 설치해주세요.\n")
            self.checks["devices_connected"] = False
            self.checks["device_count"] = 0
            return

        self._add_detail("연결된 디바이스를 검색합니다...\n")

        try:
            result = subprocess.run(
                [self.checks["adb_path"], "devices"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            )

            devices = []
            for line in result.stdout.split("\n")[1:]:
                line = line.strip()
                if line and "\t" in line:
                    device_id, status = line.split("\t")
                    if status == "device":
                        devices.append(device_id)

            if devices:
                self.checks["devices_connected"] = True
                self.checks["device_count"] = len(devices)
                self._add_detail(f"\n✓ {len(devices)}개의 디바이스가 연결되었습니다!\n\n", "success")
                for i, device_id in enumerate(devices, 1):
                    self._add_detail(f"  {i}. {device_id}\n")
                self._add_detail("\n준비 완료! 다음 단계로 진행하세요.\n")
            else:
                self.checks["devices_connected"] = False
                self.checks["device_count"] = 0
                self._add_detail("\n연결된 디바이스를 찾을 수 없습니다.\n\n", "warning")
                self._add_detail("확인사항:\n")
                self._add_detail("1. USB 케이블이 연결되어 있나요?\n")
                self._add_detail("2. 디바이스에서 USB 디버깅이 활성화되어 있나요?\n")
                self._add_detail("3. PC에서 디바이스 드라이버가 설치되어 있나요?\n\n")
                self._add_detail("디바이스 없이도 계속 진행할 수 있습니다.\n")

        except subprocess.TimeoutExpired:
            self._add_detail("안드로이드 연결 명령 제한 시간 초과\n", "error")
            self.checks["devices_connected"] = False
        except Exception as e:
            self._add_detail(f"오류 발생: {e}\n", "error")
            self.checks["devices_connected"] = False

    def _completion_step(self):
        """Final completion step"""
        self._show_details()

        # Create summary
        self._add_detail("=== 설정 완료 요약 ===\n\n", "success")

        if self.checks["adb_installed"]:
            self._add_detail(f"✓ 안드로이드 연결: 설치됨 ({self.checks['adb_path']})\n", "success")
        else:
            self._add_detail("✗ 안드로이드 연결: 미설치 (수동 설치 필요)\n", "warning")

        if self.checks["devices_connected"]:
            self._add_detail(f"✓ 디바이스: {self.checks['device_count']}개 연결됨\n", "success")
        else:
            self._add_detail("○ 디바이스: 연결되지 않음 (나중에 연결 가능)\n")

        if self.checks["python_packages"]:
            self._add_detail("✓ Python 패키지: 모두 설치됨\n", "success")
        else:
            self._add_detail("✗ Python 패키지: 일부 미설치 (pip install 필요)\n", "warning")

        self._add_detail("\n설정 파일이 생성되었습니다.\n")
        self._add_detail("\nPhoneBoard를 사용할 준비가 완료되었습니다! 🎉\n\n", "success")

        if not self.checks["adb_installed"] or not self.checks["devices_connected"]:
            self._add_detail("주의: 안드로이드 연결 또는 디바이스 관련 경고가 있습니다.\n", "warning")
            self._add_detail("메인 화면에서 [도구] → [시스템 점검]을 실행하여\n")
            self._add_detail("상세한 안내를 받을 수 있습니다.\n")

    def _find_adb(self) -> Optional[str]:
        """Find 안드로이드 연결 executable in common locations"""
        # Check PATH
        adb_path = shutil.which("adb")
        if adb_path:
            return adb_path

        # Check Laixi installation
        laixi_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        if os.path.exists(laixi_path):
            return laixi_path

        # Check Android SDK
        if sys.platform == "win32":
            possible_paths = [
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk", "platform-tools", "adb.exe"),
                os.path.join(os.environ.get("PROGRAMFILES", ""), "Android", "android-sdk", "platform-tools", "adb.exe"),
            ]
        else:
            possible_paths = [
                os.path.expanduser("~/Android/Sdk/platform-tools/adb"),
                "/usr/local/bin/adb",
            ]

        for path in possible_paths:
            if os.path.exists(path):
                return path

        return None

    def _show_details(self):
        """Show details panel"""
        self.details_text.config(state=tk.NORMAL)
        self.details_text.delete(1.0, tk.END)
        self.details_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

    def _add_detail(self, text: str, tag: str = "normal"):
        """Add text to details panel"""
        self.details_text.config(state=tk.NORMAL)
        self.details_text.insert(tk.END, text, tag)
        self.details_text.see(tk.END)
        self.details_text.config(state=tk.DISABLED)

        # Configure tags for colors
        self.details_text.tag_config("success", foreground="green")
        self.details_text.tag_config("error", foreground="red")
        self.details_text.tag_config("warning", foreground="orange")

    def _next_step(self):
        """Go to next step"""
        if self.current_step < len(self.steps) - 1:
            self._show_step(self.current_step + 1)

    def _previous_step(self):
        """Go to previous step"""
        if self.current_step > 0:
            self._show_step(self.current_step - 1)

    def _cancel_wizard(self):
        """Cancel wizard"""
        if messagebox.askyesno("취소", "초기 설정을 취소하시겠습니까?\n\n나중에 [도구] → [초기 설정]에서 다시 실행할 수 있습니다."):
            self.dialog.destroy()

    def _finish_wizard(self):
        """Complete wizard and close"""
        # Save that wizard has been completed
        self._save_wizard_completion()

        if not self.checks["adb_installed"]:
            messagebox.showwarning(
                "안드로이드 연결 미설치",
                "안드로이드 연결 프로그램이 설치되지 않았습니다.\n\nPhoneBoard의 주요 기능을 사용하려면 안드로이드 연결 프로그램이 필요합니다.\n설치 후 프로그램을 재시작해주세요."
            )
        elif not self.checks["devices_connected"]:
            messagebox.showinfo(
                "디바이스 미연결",
                "디바이스가 연결되지 않았습니다.\n\n디바이스를 연결한 후\n[디바이스] → [새로고침]을 클릭하세요."
            )
        else:
            messagebox.showinfo(
                "설정 완료",
                f"초기 설정이 완료되었습니다!\n\n{self.checks['device_count']}개의 디바이스가 준비되었습니다.\nPhoneBoard를 사용해보세요!"
            )

        self.dialog.destroy()

    def _save_wizard_completion(self):
        """Save that first-run wizard has been completed"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)

        wizard_file = config_dir / "wizard_completed.json"
        wizard_data = {
            "completed": True,
            "adb_installed": self.checks["adb_installed"],
            "adb_path": self.checks["adb_path"],
            "devices_found": self.checks["device_count"]
        }

        with open(wizard_file, "w", encoding="utf-8") as f:
            json.dump(wizard_data, f, indent=2, ensure_ascii=False)


def show_first_run_wizard(parent) -> bool:
    """
    Show first-run wizard if not completed yet

    Returns:
        True if wizard was shown, False if already completed
    """
    wizard_file = Path("config") / "wizard_completed.json"

    if wizard_file.exists():
        # Wizard already completed
        return False

    # Show wizard
    FirstRunWizard(parent)
    return True


def reset_wizard():
    """Reset wizard completion status (for testing)"""
    wizard_file = Path("config") / "wizard_completed.json"
    if wizard_file.exists():
        wizard_file.unlink()
