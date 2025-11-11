"""
Tooltip System Test Script

간단한 GUI를 띄워서 툴팁 시스템이 제대로 작동하는지 테스트합니다.
"""

import tkinter as tk
from tkinter import ttk
from gui.components.tooltip import UniversalTooltip, TooltipManager, add_tooltip


def main():
    """테스트 GUI 실행"""
    root = tk.Tk()
    root.title("PhoneBoard 툴팁 시스템 테스트")
    root.geometry("600x400")

    # 메인 프레임
    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # 제목
    title = ttk.Label(
        main_frame,
        text="툴팁 시스템 테스트 🎉",
        font=("맑은 고딕", 16, "bold")
    )
    title.pack(pady=10)

    ttk.Label(
        main_frame,
        text="아래 버튼들에 마우스를 올려보세요 (800ms 후 툴팁 표시)"
    ).pack(pady=5)

    # 테스트 1: 직접 툴팁 추가
    test1_frame = ttk.LabelFrame(main_frame, text="테스트 1: 직접 텍스트로 툴팁 추가", padding=10)
    test1_frame.pack(fill=tk.X, pady=10)

    btn1 = ttk.Button(test1_frame, text="간단한 툴팁", width=20)
    btn1.pack(side=tk.LEFT, padx=5)
    UniversalTooltip(btn1, "이것은 간단한 툴팁입니다")

    btn2 = ttk.Button(test1_frame, text="여러 줄 툴팁", width=20)
    btn2.pack(side=tk.LEFT, padx=5)
    add_tooltip(btn2, "이것은 여러 줄 툴팁입니다\n\n첫 번째 줄\n두 번째 줄\n세 번째 줄")

    btn3 = ttk.Button(test1_frame, text="빠른 툴팁 (400ms)", width=20)
    btn3.pack(side=tk.LEFT, padx=5)
    UniversalTooltip(btn3, "빠르게 나타나는 툴팁!", delay=400)

    # 테스트 2: JSON 파일에서 로드
    test2_frame = ttk.LabelFrame(main_frame, text="테스트 2: config/tooltips.json에서 로드", padding=10)
    test2_frame.pack(fill=tk.X, pady=10)

    # TooltipManager로 JSON 로드
    tooltip_manager = TooltipManager()
    tooltip_manager.load_from_json("config/tooltips.json")

    recovery_btn = ttk.Button(test2_frame, text="복구 시작", width=20)
    recovery_btn.pack(side=tk.LEFT, padx=5)
    tooltip_manager.apply_to_widget(recovery_btn, "device_panel.recovery_button")

    youtube_btn = ttk.Button(test2_frame, text="YouTube 초기화", width=20)
    youtube_btn.pack(side=tk.LEFT, padx=5)
    tooltip_manager.apply_to_widget(youtube_btn, "device_panel.youtube_reset_button")

    nekobox_btn = ttk.Button(test2_frame, text="NekoBox 배포", width=20)
    nekobox_btn.pack(side=tk.LEFT, padx=5)
    tooltip_manager.apply_to_widget(nekobox_btn, "device_panel.nekobox_deploy_button")

    # 테스트 3: 다양한 위젯
    test3_frame = ttk.LabelFrame(main_frame, text="테스트 3: 다양한 위젯에 툴팁", padding=10)
    test3_frame.pack(fill=tk.X, pady=10)

    label = ttk.Label(test3_frame, text="레이블")
    label.pack(side=tk.LEFT, padx=5)
    add_tooltip(label, "레이블에도 툴팁을 추가할 수 있습니다")

    entry = ttk.Entry(test3_frame, width=15)
    entry.pack(side=tk.LEFT, padx=5)
    add_tooltip(entry, "입력 필드에 데이터를 입력하세요")

    checkbox = ttk.Checkbutton(test3_frame, text="체크박스")
    checkbox.pack(side=tk.LEFT, padx=5)
    add_tooltip(checkbox, "체크박스에도 툴팁이 작동합니다")

    # 결과 표시
    result_frame = ttk.Frame(main_frame)
    result_frame.pack(fill=tk.X, pady=20)

    result_label = ttk.Label(
        result_frame,
        text="✅ 툴팁 시스템 로드 성공!\n\n각 버튼에 마우스를 올려 툴팁을 확인하세요.",
        font=("맑은 고딕", 10),
        foreground="green"
    )
    result_label.pack()

    # 종료 버튼
    ttk.Button(
        main_frame,
        text="닫기",
        command=root.destroy,
        width=20
    ).pack(pady=10)

    print(">>> 툴팁 테스트 GUI 실행 중...")
    print(">>> 각 버튼에 마우스를 800ms 이상 올려놓으면 툴팁이 나타납니다")
    print(">>> 테스트 후 창을 닫으세요")

    root.mainloop()


if __name__ == "__main__":
    main()
