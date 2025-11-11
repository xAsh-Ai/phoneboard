#!/usr/bin/env python3
"""
모든 파일에서 이모지를 ASCII로 변환
"""

import re
from pathlib import Path

# 이모지 매핑
EMOJI_MAP = {
    '🧪': '[TEST]',
    '✅': '[OK]',
    '❌': '[FAIL]',
    '💡': '[TIP]',
    '📱': '[DEVICE]',
    '🔍': '[SEARCH]',
    '📥': '[DOWNLOAD]',
    '⚙️': '[SETUP]',
    '🎬': '[VIDEO]',
    '🌐': '[NETWORK]',
    '⚠️': '[WARNING]',
    '🔄': '[RETRY]',
    '📊': '[STATS]',
    '🚀': '[START]',
    '🛠️': '[FIX]',
    '📦': '[PACKAGE]',
    '📸': '[SCREENSHOT]',
    '💬': '[COMMENT]',
    '⌨️': '[INPUT]',
    '⏸️': '[PAUSE]',
}

def remove_emojis_from_file(file_path: Path) -> bool:
    """파일에서 모든 이모지 제거"""
    try:
        content = file_path.read_text(encoding='utf-8')
        original_content = content

        # 이모지 교체
        for emoji, replacement in EMOJI_MAP.items():
            content = content.replace(emoji, replacement)

        # 변경사항이 있으면 저장
        if content != original_content:
            file_path.write_text(content, encoding='utf-8')
            print(f"[OK] {file_path.name}")
            return True
        else:
            print(f"[SKIP] {file_path.name} (no emojis)")
            return False

    except Exception as e:
        print(f"[ERROR] {file_path.name}: {e}")
        return False

def main():
    print("\n" + "="*60)
    print("Emoji Removal Tool")
    print("="*60 + "\n")

    # 대상 파일들
    target_files = [
        'youtube_apk_auto_installer.py',
        'wifi_auto_connector.py',
        'network_connection_manager.py',
        'youtube_apk_manager.py',
    ]

    current_dir = Path('.')
    processed = 0

    for filename in target_files:
        file_path = current_dir / filename
        if file_path.exists():
            if remove_emojis_from_file(file_path):
                processed += 1
        else:
            print(f"[SKIP] {filename} (not found)")

    print(f"\n{processed} files processed")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()
