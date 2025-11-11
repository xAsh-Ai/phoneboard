"""
First-Run Wizard Test Script

Tests the enhanced first-run wizard to verify it displays correctly and works as expected.
Week 1 Day 5-6: First-run wizard enhancement
"""

import tkinter as tk
from tkinter import ttk
from gui.components.first_run_wizard import FirstRunWizard, show_first_run_wizard, reset_wizard


def main():
    """Test first-run wizard"""
    root = tk.Tk()
    root.title("PhoneBoard First-Run Wizard 테스트")
    root.geometry("400x300")

    # Main frame
    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Title
    title = ttk.Label(
        main_frame,
        text="First-Run Wizard 테스트 🚀",
        font=("맑은 고딕", 16, "bold")
    )
    title.pack(pady=10)

    ttk.Label(
        main_frame,
        text="아래 버튼을 클릭하여 초기 설정 마법사를 테스트하세요",
        wraplength=350
    ).pack(pady=5)

    # Test buttons frame
    test_frame = ttk.LabelFrame(main_frame, text="테스트 옵션", padding=15)
    test_frame.pack(fill=tk.BOTH, expand=True, pady=15)

    def launch_wizard():
        """Launch the wizard directly"""
        FirstRunWizard(root)

    def launch_with_check():
        """Launch wizard with completion check"""
        was_shown = show_first_run_wizard(root)
        if not was_shown:
            from tkinter import messagebox
            messagebox.showinfo(
                "이미 완료됨",
                "초기 설정 마법사가 이미 완료되었습니다.\n\n'설정 초기화' 버튼을 클릭하여 다시 테스트할 수 있습니다."
            )

    def reset_completion():
        """Reset wizard completion status"""
        reset_wizard()
        from tkinter import messagebox
        messagebox.showinfo("초기화 완료", "마법사 완료 상태가 초기화되었습니다.")

    ttk.Button(
        test_frame,
        text="🪄 마법사 시작 (강제 실행)",
        command=launch_wizard,
        width=30
    ).pack(pady=5, fill=tk.X)

    ttk.Button(
        test_frame,
        text="🔍 마법사 시작 (완료 여부 확인)",
        command=launch_with_check,
        width=30
    ).pack(pady=5, fill=tk.X)

    ttk.Button(
        test_frame,
        text="🔄 설정 초기화 (다시 테스트용)",
        command=reset_completion,
        width=30
    ).pack(pady=5, fill=tk.X)

    # Instructions
    info_frame = ttk.Frame(main_frame)
    info_frame.pack(fill=tk.X, pady=10)

    info_text = ttk.Label(
        info_frame,
        text=(
            "테스트 방법:\n\n"
            "1. '마법사 시작'을 클릭하여 전체 과정을 진행해보세요\n"
            "2. 각 단계에서 '다음' 버튼을 클릭하여 진행합니다\n"
            "3. ADB 설치 여부와 디바이스 연결을 확인합니다\n"
            "4. 완료 후 '설정 초기화'로 다시 테스트할 수 있습니다"
        ),
        font=("맑은 고딕", 9),
        foreground="gray",
        justify=tk.LEFT
    )
    info_text.pack()

    # Close button
    ttk.Button(
        main_frame,
        text="닫기",
        command=root.destroy,
        width=20
    ).pack(pady=10)

    print(">>> First-Run Wizard 테스트 GUI 실행 중...")
    print(">>> 버튼을 클릭하여 마법사를 테스트하세요")

    root.mainloop()


if __name__ == "__main__":
    main()
