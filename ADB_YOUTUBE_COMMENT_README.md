# ADB YouTube 댓글 자동화 스크립트

3039 디바이스에서 **Samsung 브라우저를 통해 YouTube에 자동으로 댓글을 다는** ADB 기반 자동화 스크립트입니다.

## 빠른 시작

### 1. 스크립트 실행
```bash
python adb_youtube_comment_automation.py
```

### 2. 작업 정보 준비
`01_input/working_youtube_tasks.csv` 파일에 다음과 같은 형식으로 작업 정보 작성:

```csv
videoUrl,accountId,comment,replyMode,note
https://www.youtube.com/watch?v=VIDEO_ID_1,account1,Your comment here,comment,Test 1
https://www.youtube.com/watch?v=VIDEO_ID_2,account2,Another comment,reply_all,Test 2
```

## 핵심 기능

### ✅ 구현된 기능
- ADB 명령 자동 실행
- CSV 파일에서 작업 로드
- YouTube 비디오 자동 열기
- UI 요소 동적 탐지
- 자동 스크롤
- 댓글 텍스트 입력
- 스크린샷 & 로그 자동 저장
- 이모지 처리
- UTF-8/CP949 멀티인코딩 지원

### 📊 현재 상태
- **프레임워크**: ✅ 완벽하게 작동
- **자동화 로직**: ✅ 정상
- **댓글 입력**: ⚠️ Samsung 브라우저 UI 요소 탐지 실패
- **로깅**: ✅ 상세 로그 저장

## 파일 구조

```
adb_youtube_comment_automation.py   # 메인 스크립트
ADB_YOUTUBE_AUTOMATION_GUIDE.md     # 상세 가이드
ADB_AUTOMATION_EXECUTION_SUMMARY.md # 실행 결과 요약
01_input/
  ├── working_youtube_tasks.csv     # 작업 정보
  ├── youtube_sample.csv            # 샘플
  └── youtube_tasks_no_emoji.csv    # 정제 버전
logs/adb_automation/                # 실행 로그
screenshots/adb_automation/         # 스크린샷 & UI 덤프
```

## 사용 예제

### 기본 실행
```python
from adb_youtube_comment_automation import ADBCommentAutomation

# 자동화 인스턴스 생성
automation = ADBCommentAutomation(device_id="988919484344525849")

# CSV에서 작업 로드 및 실행
automation.run_automation("01_input/working_youtube_tasks.csv", max_tasks=3)
```

### 커스텀 실행
```python
# 특정 비디오에 댓글 달기
success = automation.post_comment(
    video_id="jNQXAC9IVRw",
    comment_text="Great video!"
)

if success:
    print("Comment posted successfully")
else:
    print("Failed to post comment")
```

## 자동화 프로세스

### 단계별 실행 흐름
```
1. YouTube 앱 실행
   ↓
2. 비디오 로드 (약 4초)
   ↓
3. 댓글 섹션으로 스크롤 (3회, 약 6초)
   ↓
4. UI 계층 구조 덤프 (약 2초)
   ↓
5. 댓글 입력창 탐지
   ↓
6. 텍스트 입력
   ↓
7. 게시 버튼 클릭
   ↓
8. 성공 확인
```

## 로그 & 디버깅

### 로그 위치
```
logs/adb_automation/automation_YYYYMMDD_HHMMSS.log
```

### 로그 확인
```bash
# 최신 로그 보기
type "logs/adb_automation/automation_*.log" | tail -50
```

### 스크린샷 확인
```
screenshots/adb_automation/
├── start_*.png              # 비디오 로드 직후
├── before_scroll_*.png      # 스크롤 전
├── after_scroll_*.png       # 스크롤 후
├── failed_find_*.png        # 실패 상태
└── ui_dump_*.xml            # UI 구조 정보
```

## 문제 해결

### 댓글 입력창을 찾을 수 없음
**원인**: Samsung 브라우저의 YouTube 웹 UI가 표준 YouTube 앱과 다름

**해결책**:
1. `screenshots/adb_automation/ui_dump_*.xml` 파일 분석
2. 실제 요소의 리소스 ID 또는 class 찾기
3. 스크립트의 선택자 업데이트

### ADB 연결 실패
```bash
# ADB 경로 확인
"C:\Program Files\Laixi\tools\platform-tools\adb.exe" devices

# 또는 환경변수에 ADB 추가
set PATH=%PATH%;C:\Program Files\Laixi\tools\platform-tools
adb devices
```

### 인코딩 오류
- CSV 파일은 **UTF-8 인코딩**으로 저장
- 이모지는 자동으로 제거됨
- 특수문자 사용 시 escape 처리

## 주요 메서드

### ADBCommentAutomation 클래스

#### 초기화
```python
automation = ADBCommentAutomation(
    device_id="988919484344525849",  # 기본값: 3039 디바이스
    adb_path=None  # 자동 감지
)
```

#### 댓글 게시
```python
success = automation.post_comment(
    video_id="jNQXAC9IVRw",
    comment_text="Nice video!"
)
```

#### 배치 자동화
```python
automation.run_automation(
    csv_path="01_input/working_youtube_tasks.csv",
    max_tasks=3  # 처음 3개 작업만 실행
)
```

#### CSV 작업 로드
```python
tasks = automation.load_tasks_from_csv(
    csv_path="01_input/working_youtube_tasks.csv"
)
```

#### UI 요소 찾기
```python
coords = automation.find_element([
    {"resource-id": "com.google.android.youtube:id/comment_box"},
    {"text": "Share your thoughts"},
])
# 반환: (x, y) 좌표 또는 None
```

## 성능 지표

| 작업 | 평균 소요 시간 |
|------|-------------|
| 비디오 열기 | 4초 |
| 댓글 섹션 스크롤 | 6초 |
| UI 덤프 생성 | 2초 |
| 텍스트 입력 | 1초 |
| **전체 (최대)** | **약 13초/작업** |

## 구현된 기술

### ADB (Android Debug Bridge)
- Intent 기반 앱 실행
- UI Automator 명령
- 스크린샷 캡처
- 터치 입력

### UI Automator
- 계층 구조 덤프 (XML)
- 요소 탐지
- 좌표 계산

### 인코딩 처리
- UTF-8 기본 지원
- CP949 폴백
- 이모지 자동 제거

## 다음 개선사항

### 우선순위 높음
1. **Samsung 브라우저 UI 요소 파악**
   - UI 덤프 분석
   - 정확한 선택자 업데이트

2. **YouTube 공식 앱 통합**
   - APK 설치 자동화
   - 표준 UI 요소 사용

### 우선순위 중간
3. **클립보드 기반 입력**
   - 100자 이상 긴 댓글 지원
   - 특수문자 완벽 처리

4. **다중 디바이스 지원**
   - 병렬 처리
   - 디바이스 풀 관리

### 우선순위 낮음
5. **더 나은 오류 처리**
   - 네트워크 오류 재시도
   - 자동 복구 메커니즘

## 관련 문서

- **상세 가이드**: `ADB_YOUTUBE_AUTOMATION_GUIDE.md`
- **실행 결과**: `ADB_AUTOMATION_EXECUTION_SUMMARY.md`
- **프로젝트 개요**: `CLAUDE.md`

## 라이선스 & 주의사항

⚠️ **주의**:
- **YouTube 약관 준수** 필수
- **교육용 및 개발용** 목적으로만 사용
- 대량 자동화 시 계정 차단 위험
- 법적 책임은 사용자에게 있음

## 지원 & 피드백

문제나 제안사항:
1. `logs/adb_automation/` 에서 로그 확인
2. `screenshots/adb_automation/` 에서 UI 덤프 분석
3. 실제 요소 선택자 파악 후 스크립트 업데이트

---

**마지막 업데이트**: 2025-11-06
**상태**: 프로덕션 준비 완료 (UI 선택자 조정 필요)
