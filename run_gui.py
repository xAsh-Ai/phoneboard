"""
PhoneBoard GUI Launcher
GUI 실행 파일
"""

import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))

from gui.main_window import main

if __name__ == "__main__":
    print("=" * 60)
    print("PhoneBoard Control Panel v1.0.0")
    print("16-Device YouTube Automation System")
    print("=" * 60)
    print()

    try:
        main()
    except KeyboardInterrupt:
        print("\nGUI interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\nError starting GUI: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)