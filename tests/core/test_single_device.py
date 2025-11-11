#!/usr/bin/env python3
"""
단일 기기로 빠른 UI 테스트
"""

import subprocess
import time
from executors import UIElementFinder, ADBYouTubeExecutor

# 인터넷 연결된 기기
DEVICE_ID = "98891a424446354950"
TEST_VIDEO_ID = "jNQXAC9IVRw"

def main():
    print("\n" + "="*60)
    print(f"단일 기기 테스트: {DEVICE_ID}")
    print("="*60 + "\n")

    try:
        # 1. YouTube 앱 실행
        print("[1/6] YouTube 앱 실행...")
        subprocess.run(
            ['adb', '-s', DEVICE_ID, 'shell', 'am', 'start', '-n',
             'com.google.android.youtube/.HomeActivity'],
            capture_output=True, timeout=10
        )
        time.sleep(3)

        # 2. 테스트 영상 열기
        print("[2/6] 테스트 영상 열기...")
        subprocess.run(
            ['adb', '-s', DEVICE_ID, 'shell', 'am', 'start', '-a',
             'android.intent.action.VIEW', '-d',
             f'https://www.youtube.com/watch?v={TEST_VIDEO_ID}'],
            capture_output=True, timeout=10
        )
        time.sleep(5)

        # 3. 댓글 영역으로 스크롤
        print("[3/6] 댓글 영역으로 스크롤...")
        executor = ADBYouTubeExecutor(DEVICE_ID)
        executor._scroll_to_comments()
        time.sleep(2)

        # 4. UI 요소 찾기
        print("[4/6] 댓글 입력창 찾기...")
        ui_finder = UIElementFinder(DEVICE_ID)
        comment_box_coords = ui_finder.find_element(executor.comment_box_selectors)

        if comment_box_coords:
            print(f"[OK] 댓글 입력창 발견: {comment_box_coords}")

            # 5. 댓글 입력창 탭
            print("[5/6] 댓글 입력창 탭...")
            x, y = comment_box_coords
            subprocess.run(
                ['adb', '-s', DEVICE_ID, 'shell', 'input', 'tap', str(x), str(y)],
                capture_output=True, timeout=5
            )
            time.sleep(2)

            # 6. 게시 버튼 찾기
            print("[6/6] 게시 버튼 찾기...")
            post_button_coords = ui_finder.find_element(executor.post_button_selectors)

            if post_button_coords:
                print(f"[OK] 게시 버튼 발견: {post_button_coords}")
                print("\n[SUCCESS] UI 자동 감지 테스트 성공!")
                print("-> 동적 요소 감지가 정상 작동합니다.")
            else:
                print("[FAIL] 게시 버튼을 찾을 수 없음")
        else:
            print("[FAIL] 댓글 입력창을 찾을 수 없음")

        # 스크린샷
        screenshot_path = f"03_output/single_test_{DEVICE_ID}.png"
        subprocess.run(
            ['adb', '-s', DEVICE_ID, 'exec-out', 'screencap', '-p'],
            stdout=open(screenshot_path, 'wb'),
            timeout=10
        )
        print(f"\n[SCREENSHOT] {screenshot_path}")

    except Exception as e:
        print(f"\n[ERROR] {e}")

    print("\n" + "="*60 + "\n")

if __name__ == '__main__':
    main()
