"""
PhoneBoard GUI Launcher (No Console)
더블클릭으로 실행 - 콘솔 창 없이 실행됩니다
"""

import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))

try:
    from gui.main_window import main
    main()
except Exception as e:
    # 에러 발생 시 메시지 박스로 표시
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()

    messagebox.showerror(
        "PhoneBoard 시작 오류",
        f"프로그램 시작에 실패했습니다.\n\n"
        f"오류: {str(e)}\n\n"
        f"해결 방법:\n"
        f"1. Python 3.8 이상이 설치되어 있는지 확인\n"
        f"2. 터미널에서 'pip install -r requirements.txt' 실행\n"
        f"3. 문제가 계속되면 run_phoneboard.bat으로 실행해보세요"
    )
