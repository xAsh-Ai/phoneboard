#!/usr/bin/env python3
"""
실제 PhoneBoard 기기로 개선된 UI 자동 감지 테스트
"""

import subprocess
import time
from typing import List, Tuple
from executors import UIElementFinder, ADBYouTubeExecutor, ExecResult

def get_connected_devices() -> List[str]:
    """연결된 ADB 기기 목록"""
    result = subprocess.run(['adb', 'devices'], capture_output=True, text=True)
    devices = []
    for line in result.stdout.strip().split('\n')[1:]:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            devices.append(device_id)
    return devices

def test_ui_element_detection(device_id: str) -> dict:
    """단일 기기에서 UI 요소 감지 테스트"""
    print(f"\n{'='*60}")
    print(f"테스트 기기: {device_id}")
    print(f"{'='*60}")

    results = {
        'device_id': device_id,
        'screen_size': None,
        'ui_dump_success': False,
        'comment_box_found': False,
        'comment_box_coords': None,
        'post_button_found': False,
        'post_button_coords': None,
        'error': None
    }

    try:
        # 1. UI Finder 초기화
        ui_finder = UIElementFinder(device_id)

        # 2. 화면 크기 감지
        size_result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'wm', 'size'],
            capture_output=True, text=True, timeout=5
        )
        if 'Physical size:' in size_result.stdout:
            results['screen_size'] = size_result.stdout.split('Physical size:')[1].strip()

        # 3. YouTube 앱 실행
        print(f"  [1/5] YouTube 앱 실행 중...")
        subprocess.run(
            ['adb', '-s', device_id, 'shell', 'am', 'start', '-n',
             'com.google.android.youtube/.HomeActivity'],
            capture_output=True, timeout=10
        )
        time.sleep(3)

        # 4. UI 계층 덤프 테스트
        print(f"  [2/5] UI 계층 덤프 테스트...")
        root = ui_finder.dump_ui_hierarchy()
        if root is not None:
            results['ui_dump_success'] = True
            element_count = len(root.findall('.//*'))
            print(f"  [OK] UI 덤프 성공 (요소 {element_count}개 발견)")
        else:
            print(f"  [FAIL] UI 덤프 실패")
            results['error'] = "UI dump failed"
            return results

        # 5. 테스트 영상으로 이동
        print(f"  [3/5] 테스트 영상 열기...")
        test_video_id = "jNQXAC9IVRw"
        subprocess.run(
            ['adb', '-s', device_id, 'shell', 'am', 'start', '-a',
             'android.intent.action.VIEW', '-d',
             f'https://www.youtube.com/watch?v={test_video_id}'],
            capture_output=True, timeout=10
        )
        time.sleep(5)

        # 6. 댓글 영역으로 스크롤
        print(f"  [4/5] 댓글 영역으로 스크롤...")
        executor = ADBYouTubeExecutor(device_id)
        executor._scroll_to_comments()
        time.sleep(2)

        # 7. 댓글 입력창 찾기 테스트
        print(f"  [5/5] UI 요소 감지 테스트...")
        comment_box_coords = ui_finder.find_element(executor.comment_box_selectors)
        if comment_box_coords:
            results['comment_box_found'] = True
            results['comment_box_coords'] = comment_box_coords
            print(f"  [OK] 댓글 입력창 발견: {comment_box_coords}")

            # 입력창 탭하여 활성화
            x, y = comment_box_coords
            subprocess.run(
                ['adb', '-s', device_id, 'shell', 'input', 'tap', str(x), str(y)],
                capture_output=True, timeout=5
            )
            time.sleep(2)

            # 게시 버튼 찾기
            post_button_coords = ui_finder.find_element(executor.post_button_selectors)
            if post_button_coords:
                results['post_button_found'] = True
                results['post_button_coords'] = post_button_coords
                print(f"  [OK] 게시 버튼 발견: {post_button_coords}")
            else:
                print(f"  [FAIL] 게시 버튼을 찾을 수 없음")
        else:
            print(f"  [FAIL] 댓글 입력창을 찾을 수 없음")

        # 스크린샷 저장
        screenshot_path = f"03_output/ui_test_{device_id}.png"
        subprocess.run(
            ['adb', '-s', device_id, 'exec-out', 'screencap', '-p'],
            stdout=open(screenshot_path, 'wb'),
            timeout=10
        )
        print(f"  [SCREENSHOT] 저장: {screenshot_path}")

    except Exception as e:
        results['error'] = str(e)
        print(f"  [ERROR] 오류 발생: {e}")

    return results

def main():
    print("\n" + "="*60)
    print("PhoneBoard 실제 기기 UI 감지 테스트")
    print("="*60)

    devices = get_connected_devices()
    print(f"\n연결된 기기: {len(devices)}대")

    if not devices:
        print("오류: 연결된 기기가 없습니다.")
        return

    # 처음 3대만 테스트 (빠른 검증)
    test_devices = devices[:3]
    print(f"테스트 대상: {len(test_devices)}대 (빠른 검증)\n")

    all_results = []
    for device_id in test_devices:
        result = test_ui_element_detection(device_id)
        all_results.append(result)
        time.sleep(1)

    # 결과 요약
    print("\n" + "="*60)
    print("테스트 결과 요약")
    print("="*60)

    success_count = sum(1 for r in all_results if r['comment_box_found'])
    print(f"\n[OK] UI 감지 성공: {success_count}/{len(all_results)}대")

    for i, result in enumerate(all_results, 1):
        status = "[OK]" if result['comment_box_found'] else "[FAIL]"
        print(f"\n기기 {i}: {result['device_id'][:8]}...")
        print(f"  상태: {status}")
        print(f"  화면 크기: {result['screen_size']}")
        print(f"  UI 덤프: {'성공' if result['ui_dump_success'] else '실패'}")
        print(f"  댓글 입력창: {'발견' if result['comment_box_found'] else '미발견'} {result['comment_box_coords'] or ''}")
        print(f"  게시 버튼: {'발견' if result['post_button_found'] else '미발견'} {result['post_button_coords'] or ''}")
        if result['error']:
            print(f"  오류: {result['error']}")

    print("\n" + "="*60)

    # 모든 기기에서 성공했는지 확인
    if success_count == len(all_results):
        print("[SUCCESS] 모든 테스트 기기에서 UI 자동 감지 성공!")
        print("  -> 개선된 executors.py가 다양한 화면 레이아웃을 처리할 수 있습니다.")
    elif success_count > 0:
        print(f"[PARTIAL] 일부 기기에서만 성공 ({success_count}/{len(all_results)})")
        print("  -> 셀렉터 체인을 추가로 보완해야 합니다.")
    else:
        print("[FAIL] 모든 기기에서 UI 감지 실패")
        print("  -> YouTube 앱 버전 또는 로그인 상태를 확인해야 합니다.")

    print("="*60 + "\n")

if __name__ == '__main__':
    main()
