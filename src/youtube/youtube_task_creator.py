"""
YouTube 작업 생성 및 실행 테스트
"""

import json
from pathlib import Path

def create_youtube_tasks():
    """테스트용 YouTube 작업 생성"""
    
    # 테스트용 YouTube 작업 데이터
    youtube_data = [
        {
            "videoUrl": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "accountId": "test_account_1", 
            "comment": "Great video! 👍",
            "replyMode": "comment",
            "note": "Test comment automation"
        },
        {
            "videoUrl": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "accountId": "test_account_2",
            "comment": "Thanks for sharing!",
            "replyMode": "reply_all", 
            "note": "Test reply automation"
        },
        {
            "videoUrl": "https://www.youtube.com/watch?v=9bZkp7q19f0",
            "accountId": "test_account_3",
            "comment": "Amazing content!",
            "replyMode": "comment",
            "note": "Test second video"
        }
    ]
    
    # CSV 형태로 저장 (기존 시스템과 호환)
    csv_content = "videoUrl,accountId,comment,replyMode,note\n"
    for task in youtube_data:
        csv_content += f"{task['videoUrl']},{task['accountId']},{task['comment']},{task['replyMode']},{task['note']}\n"
    
    # 입력 파일 생성
    input_dir = Path("01_input")
    input_dir.mkdir(exist_ok=True)
    
    with open(input_dir / "youtube_test_tasks.csv", "w", encoding="utf-8") as f:
        f.write(csv_content)
    
    print("✅ YouTube 테스트 작업 파일 생성 완료:")
    print(f"📁 {input_dir / 'youtube_test_tasks.csv'}")
    print(f"📊 총 {len(youtube_data)}개 작업 생성")
    
    return input_dir / "youtube_test_tasks.csv"

def main():
    print("🚀 YouTube 작업 생성 및 실행 테스트...")
    
    # 1. 테스트 작업 생성
    task_file = create_youtube_tasks()
    
    # 2. 기존 샘플 파일 백업 및 교체
    sample_file = Path("01_input/youtube_sample.csv")
    if sample_file.exists():
        backup_file = Path("01_input/youtube_sample_backup.csv")
        sample_file.rename(backup_file)
        print(f"📋 기존 샘플 파일 백업: {backup_file}")
    
    # 새 테스트 파일을 샘플 파일로 복사
    import shutil
    shutil.copy2(task_file, sample_file)
    print(f"📋 테스트 파일을 샘플 파일로 설정: {sample_file}")
    
    print("\n🎯 이제 다음 명령어로 실행하세요:")
    print("python main.py")
    print("\n📊 실행 후 진행 상황을 모니터링할 수 있습니다!")

if __name__ == "__main__":
    main()








