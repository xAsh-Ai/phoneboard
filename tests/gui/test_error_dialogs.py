"""
Error Dialog System Test Script

Tests all error dialog types to verify they display correctly and work as expected.
"""

import tkinter as tk
from tkinter import ttk
from gui.components.error_dialog import (
    SmartErrorDialog,
    ErrorDialogBuilder,
    ErrorSolutionRegistry,
    show_error
)


class MockController:
    """Mock controller for testing error dialog solutions"""

    def auto_install_adb(self):
        print(">>> [MOCK] Auto-installing ADB...")
        return True

    def scan_devices(self):
        print(">>> [MOCK] Scanning for devices...")
        return True

    def reconnect_device(self, device_id):
        print(f">>> [MOCK] Reconnecting device: {device_id}")
        return True

    def retry_youtube_install(self):
        print(">>> [MOCK] Retrying YouTube installation...")
        return True

    def retry_nekobox_deploy(self):
        print(">>> [MOCK] Retrying NekoBox deployment...")
        return True

    def check_network(self):
        print(">>> [MOCK] Checking network connectivity...")
        return True

    def request_admin_permissions(self):
        print(">>> [MOCK] Requesting admin permissions...")
        return True

    def clear_device_storage(self):
        print(">>> [MOCK] Clearing device storage...")
        return True

    def fix_json_config(self):
        print(">>> [MOCK] Fixing JSON configuration...")
        return True


def main():
    """Test GUI with all error dialog types"""
    root = tk.Tk()
    root.title("PhoneBoard 에러 다이얼로그 시스템 테스트")
    root.geometry("800x600")

    controller = MockController()

    # Main frame
    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Title
    title = ttk.Label(
        main_frame,
        text="에러 다이얼로그 시스템 테스트",
        font=("맑은 고딕", 16, "bold")
    )
    title.pack(pady=10)

    ttk.Label(
        main_frame,
        text="아래 버튼을 클릭하여 각 에러 다이얼로그를 확인하세요"
    ).pack(pady=5)

    # Test 1: Registry-based errors
    test1_frame = ttk.LabelFrame(main_frame, text="테스트 1: ErrorSolutionRegistry (9가지 에러 타입)", padding=10)
    test1_frame.pack(fill=tk.X, pady=10)

    registry_buttons = [
        ("ADB 없음", lambda: show_error(root, "adb_not_found", controller)),
        ("디바이스 없음", lambda: show_error(root, "no_devices_found", controller)),
        ("디바이스 오프라인", lambda: show_error(root, "device_offline", controller, device_id="DEVICE-1")),
        ("YouTube 설치 실패", lambda: show_error(root, "youtube_install_failed", controller)),
        ("NekoBox 배포 실패", lambda: show_error(root, "nekobox_deploy_failed", controller)),
        ("네트워크 오류", lambda: show_error(root, "network_error", controller)),
        ("권한 거부", lambda: show_error(root, "permission_denied", controller)),
        ("저장 공간 부족", lambda: show_error(root, "insufficient_storage", controller)),
        ("JSON 파싱 에러", lambda: show_error(root, "json_parse_error", controller)),
    ]

    for i, (text, command) in enumerate(registry_buttons):
        btn = ttk.Button(test1_frame, text=text, command=command, width=20)
        row = i // 3
        col = i % 3
        btn.grid(row=row, column=col, padx=5, pady=5, sticky="ew")

    # Configure grid weights for even spacing
    for i in range(3):
        test1_frame.columnconfigure(i, weight=1)

    # Test 2: Custom error with builder
    test2_frame = ttk.LabelFrame(main_frame, text="테스트 2: ErrorDialogBuilder (커스텀 에러)", padding=10)
    test2_frame.pack(fill=tk.X, pady=10)

    def show_custom_error():
        builder = ErrorDialogBuilder(root)
        builder.set_title("커스텀 에러 제목")
        builder.set_message(
            "이것은 ErrorDialogBuilder로 생성한 커스텀 에러입니다.\n\n"
            "여러 줄로 된 설명을 추가할 수 있고,\n"
            "원하는 만큼 솔루션 버튼을 추가할 수 있습니다."
        )
        builder.add_solution("해결 방법 1", lambda: print(">>> Solution 1 clicked"))
        builder.add_solution("해결 방법 2", lambda: print(">>> Solution 2 clicked"))
        builder.add_solution("해결 방법 3", lambda: print(">>> Solution 3 clicked"))
        builder.set_technical_details(
            "기술 상세 정보:\n"
            "- 에러 코드: CUSTOM_001\n"
            "- 발생 위치: test_error_dialogs.py:line 123\n"
            "- 스택 트레이스: ...\n"
            "- 시스템 정보: Windows 10, Python 3.11"
        )
        builder.set_help_url("https://github.com/yourusername/phoneboard/wiki/custom-errors")
        builder.show()

    ttk.Button(
        test2_frame,
        text="커스텀 에러 보기",
        command=show_custom_error,
        width=30
    ).pack(pady=5)

    # Test 3: Direct SmartErrorDialog
    test3_frame = ttk.LabelFrame(main_frame, text="테스트 3: SmartErrorDialog (직접 생성)", padding=10)
    test3_frame.pack(fill=tk.X, pady=10)

    def show_direct_error():
        solutions = [
            ("자동 수정", lambda: print(">>> Auto-fix clicked")),
            ("수동 수정 가이드", lambda: print(">>> Manual guide clicked")),
            ("무시하고 계속", lambda: print(">>> Ignore clicked"))
        ]

        dialog = SmartErrorDialog(
            parent=root,
            title="직접 생성한 에러 다이얼로그",
            message="SmartErrorDialog 클래스를 직접 인스턴스화하여 생성한 에러입니다.\n\n모든 파라미터를 직접 제어할 수 있습니다.",
            solutions=solutions,
            technical_details="Error trace: line 456 in module.py\nException: ValueError('Invalid input')",
            help_url="https://example.com/help"
        )

    ttk.Button(
        test3_frame,
        text="직접 생성한 에러 보기",
        command=show_direct_error,
        width=30
    ).pack(pady=5)

    # Test 4: Error without solutions
    test4_frame = ttk.LabelFrame(main_frame, text="테스트 4: 솔루션 없는 에러 (정보성)", padding=10)
    test4_frame.pack(fill=tk.X, pady=10)

    def show_info_error():
        dialog = SmartErrorDialog(
            parent=root,
            title="정보성 메시지",
            message="작업이 이미 진행 중입니다.\n\n현재 작업이 완료될 때까지 기다려주세요.",
            solutions=None,  # No solutions - just informational
            technical_details="Task ID: 12345\nStatus: RUNNING\nProgress: 45%"
        )

    ttk.Button(
        test4_frame,
        text="정보성 에러 보기",
        command=show_info_error,
        width=30
    ).pack(pady=5)

    # Results display
    result_frame = ttk.Frame(main_frame)
    result_frame.pack(fill=tk.X, pady=20)

    result_label = ttk.Label(
        result_frame,
        text="에러 다이얼로그 시스템 로드 완료!\n\n"
             "각 버튼을 클릭하여 다양한 에러 다이얼로그를 테스트하세요.\n"
             "솔루션 버튼 클릭 시 콘솔에 [MOCK] 메시지가 출력됩니다.",
        font=("맑은 고딕", 10),
        foreground="green"
    )
    result_label.pack()

    # Close button
    ttk.Button(
        main_frame,
        text="닫기",
        command=root.destroy,
        width=20
    ).pack(pady=10)

    print(">>> 에러 다이얼로그 테스트 GUI 실행 중...")
    print(">>> 각 버튼을 클릭하여 에러 다이얼로그를 확인하세요")
    print(">>> 솔루션 버튼 클릭 시 이 콘솔에 메시지가 출력됩니다")

    root.mainloop()


if __name__ == "__main__":
    main()
