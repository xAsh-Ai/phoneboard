"""
PhoneBoard YouTube 자동화 테스트 실행기
"""

import json
from pathlib import Path
from laixi_automation_bridge import LaixiAutomationBridge

def main():
    print("🚀 PhoneBoard YouTube 자동화 테스트 시작...")
    
    # 브리지 초기화
    bridge = LaixiAutomationBridge()
    
    # 테스트용 YouTube 작업 설정
    youtube_tasks = [
        {
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "actions": [
                {"type": "like"},
                {"type": "comment", "text": "Great video! 👍"},
                {"type": "wait", "seconds": 5}
            ]
        }
    ]
    
    print("📋 YouTube 작업 설정:")
    print(json.dumps(youtube_tasks, ensure_ascii=False, indent=2))
    
    # 1. YouTube 설정 파일 생성
    print("\n📝 YouTube 설정 파일 생성 중...")
    bridge.create_youtube_config(youtube_tasks)
    print("✅ YouTube 설정 파일 생성 완료")
    
    # 2. 마스터 자동화 실행
    print("\n🎯 마스터 자동화 실행 중...")
    execution_results = bridge.execute_master_automation()
    print("실행 결과:", execution_results)
    
    # 3. 진행 상황 모니터링 (5분 타임아웃)
    print("\n👀 진행 상황 모니터링 시작...")
    final_results = bridge.monitor_automation_progress(timeout_minutes=5)
    
    # 4. 최종 결과 출력
    print("\n🎉 최종 결과:")
    print(json.dumps(final_results, ensure_ascii=False, indent=2))
    
    # 5. 성공/실패 통계
    success_count = 0
    total_count = len(final_results)
    
    for device_id, result in final_results.items():
        if isinstance(result, dict) and result.get("results"):
            device_success = sum(1 for r in result["results"] if r.get("status") == "SUCCESS")
            total_steps = result.get("total_steps", 0)
            print(f"📱 {device_id}: {device_success}/{total_steps} 단계 성공")
            if device_success == total_steps and total_steps > 0:
                success_count += 1
    
    print(f"\n📊 전체 통계: {success_count}/{total_count} 디바이스 완전 성공")

if __name__ == "__main__":
    main()





