#!/usr/bin/env python3
"""
show_toast() 호출 검증 스크립트
잘못된 파라미터 순서를 찾습니다.
"""

import re
import os
from pathlib import Path

def check_show_toast_calls():
    """전체 프로젝트에서 show_toast 호출 검증"""

    files_to_check = []
    for root, dirs, files in os.walk('.'):
        # 제외할 디렉토리
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
        for file in files:
            if file.endswith('.py'):
                files_to_check.append(os.path.join(root, file))

    print(f"[INFO] 검사할 파일: {len(files_to_check)}개\n")

    issues = []
    safe_calls = 0

    for filepath in files_to_check:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            content = ''.join(lines)

            # show_toast 호출 찾기 (멀티라인 포함)
            matches = re.finditer(
                r'show_toast\s*\([^)]+\)',
                content,
                re.MULTILINE | re.DOTALL
            )

            for match in matches:
                call = match.group()

                # 함수 정의는 제외
                if 'def show_toast' in call:
                    continue

                # notification_type= 키워드 인자가 있으면 안전
                if 'notification_type=' in call:
                    safe_calls += 1
                    continue

                # 의심스러운 패턴: 3번째 인자에 문자열 리터럴
                # show_toast(parent, "msg", "success") 형태
                if re.search(r',\s*["\'](?:info|success|warning|error)["\']\s*\)', call):
                    # 라인 번호 찾기
                    line_num = content[:match.start()].count('\n') + 1
                    issues.append({
                        'file': filepath,
                        'line': line_num,
                        'call': call.strip()[:100]
                    })
        except Exception as e:
            # 파일 읽기 오류는 무시
            pass

    # 결과 출력
    print("="*70)
    if issues:
        print(f"[WARNING] {len(issues)}개의 잠재적 문제 발견:\n")
        for issue in issues:
            print(f"[FILE] {issue['file']}:{issue['line']}")
            print(f"       {issue['call']}")
            print()
    else:
        print("[OK] 모든 show_toast 호출이 안전합니다!")

    print(f"[STATS] 통계:")
    print(f"        - 안전한 호출: {safe_calls}개")
    print(f"        - 문제 호출: {len(issues)}개")
    print("="*70)

    return len(issues) == 0

if __name__ == "__main__":
    success = check_show_toast_calls()
    exit(0 if success else 1)
