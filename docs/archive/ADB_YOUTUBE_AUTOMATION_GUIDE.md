# ADB YouTube 댓글 자동화 스크립트 가이드

## 개요

3039 디바이스(Samsung 브라우저에서 YouTube 접속 중)를 대상으로 하는 **ADB 기반 YouTube 댓글 자동화 스크립트**입니다.

- 파일: `adb_youtube_comment_automation.py`
- 작업 정보 소스: `01_input/` 폴더의 CSV 파일
- 로그: `logs/adb_automation/` 폴더
- 스크린샷: `screenshots/adb_automation/` 폴더

## 주요 기능

### 1. CSV 기반 작업 관리
- `01_input/working_youtube_tasks.csv` 또는 `01_input/youtube_sample.csv` 파일로부터 작업 로드
- 필수 컬럼: `videoUrl`, `accountId`, `comment`, `replyMode`, `note`
- 이모지 자동 제거 (인코딩 호환성)

### 2. ADB 기반 UI 자동화
- 동적 UI 요소 선택자를 통한 댓글 입력창 탐지
- 멀티셀렉터 폴백 체인 (YouTube 앱 변형 대응)
- UI Automator XML 덤프 기반 요소 좌표 추출

### 3. 자동화 프로세스
```
1. YouTube 비디오 열기 (Intent 기반)
   → am start -a android.intent.action.VIEW -d "https://youtube.com/watch?v=VIDEO_ID"

2. 댓글 섹션으로 스크롤
   → input swipe로 화면 아래로 스크롤 (3회)

3. 댓글 입력창 찾기
   → uiautomator dump로 UI 계층 구조 추출
   → XML 파싱으로 요소 좌표 계산

4. 댓글 텍스트 입력
   → input tap으로 입력창 활성화
   → input text로 텍스트 입력 (100자 이상은 클립보드 사용)

5. 게시 버튼 클릭
   → find_element로 게시 버튼 위치 파악
   → input tap으로 버튼 클릭

6. 성공 확인
   → 입력창이 초기화되었는지 확인
```

## 사용 방법

### 기본 실행
```bash
python adb_youtube_comment_automation.py
```

### 디바이스 ID 변경
```python
# adb_youtube_comment_automation.py의 main() 함수 수정
device_id = "YOUR_DEVICE_ID"  # 예: 988919484344525849
```

### CSV 파일 포맷
```csv
videoUrl,accountId,comment,replyMode,note
https://www.youtube.com/watch?v=jNQXAC9IVRw,account_1,Nice video!,comment,First test
https://www.youtube.com/watch?v=kJQP7kiw5Fk,account_2,Great content!,reply_all,Second test
```

## 현재 상태 (2025-11-06)

### 성공한 부분
✅ ADB 명령 실행 프레임워크
✅ CSV 파일 로드 및 파싱
✅ 이모지 자동 제거
✅ 인코딩 호환성 처리 (UTF-8/CP949)
✅ UI 계층 구조 덤프 및 저장
✅ 스크린샷 캡처
✅ 스크롤 자동화
✅ 로깅 시스템

### 미해결 사항
⚠️ **댓글 입력창 탐지 실패**
- Samsung 브라우저의 YouTube 웹 UI 요소 선택자가 표준과 다름
- 해결 방법: 생성된 UI 덤프 파일을 분석하여 실제 요소 이름 파악 필요

### 로그 파일
모든 실행 로그는 `logs/adb_automation/automation_YYYYMMDD_HHMMSS.log`에 저장됩니다.

### 스크린샷 & UI 덤프
- **스크린샷**: `screenshots/adb_automation/` - 각 단계의 화면 상태
- **UI 덤프**: `screenshots/adb_automation/ui_dump_*.xml` - 요소 탐지에 사용된 XML

## Samsung 브라우저 YouTube UI 분석

현재 스크립트가 요소를 찾지 못하는 이유는 Samsung 브라우저에서의 YouTube 웹 페이지가 표준 YouTube 앱과 다른 구조를 가지기 때문입니다.

### 필요한 분석 단계

1. **UI 덤프 파일 검토**
   ```bash
   # 생성된 UI 덤프 파일 확인
   type "screenshots/adb_automation/ui_dump_20251106_*.xml" | find /V "<?xml"
   ```

2. **댓글 입력창 요소 찾기**
   - UI 덤프에서 "comment", "input", "text" 관련 요소 검색
   - 실제 리소스 ID 또는 텍스트 값 파악

3. **선택자 업데이트**
   ```python
   # adb_youtube_comment_automation.py 수정
   self.comment_box_selectors = [
       {"resource-id": "actual.resource.id.from.ui.dump"},
       {"class": "android.widget.EditText"},  # 추가 옵션
       # ... 기타 선택자
   ]
   ```

## 다음 단계

### 옵션 1: Samsung 브라우저 YouTube UI 최적화
- UI 덤프 파일 분석
- 정확한 요소 선택자 파악
- 스크립트 선택자 업데이트

### 옵션 2: YouTube 앱 설치 후 자동화
- APK 설치 스크립트 활용
- YouTube 공식 앱의 표준화된 UI 사용
- 더 안정적인 자동화 가능

### 옵션 3: Laixi 플랫폼 통합
- 기존 `ADBYouTubeExecutor`와 `LaixiAutomationBridge` 활용
- 하이브리드 자동화 구현

## 트러블슈팅

### ADB 연결 실패
```bash
# ADB 경로 확인
where adb
# 또는
"C:\Program Files\Laixi\tools\platform-tools\adb.exe" devices
```

### UI 덤프 실패
```bash
# 디바이스에서 수동으로 덤프
adb -s DEVICE_ID shell uiautomator dump /sdcard/window_dump.xml
adb -s DEVICE_ID pull /sdcard/window_dump.xml
```

### 인코딩 오류
- 스크립트는 이미 UTF-8/CP949 인코딩을 자동으로 처리합니다
- CSV 파일은 **반드시 UTF-8 인코딩**으로 저장하세요

## 핵심 클래스 & 메서드

### ADBCommentAutomation
- `__init__()` - 초기화 (ADB 경로 자동 감지)
- `post_comment(video_id, comment_text)` - 주요 자동화 함수
- `find_element(selectors)` - UI 요소 동적 탐지
- `load_tasks_from_csv(csv_path)` - CSV 작업 로드
- `run_automation(csv_path, max_tasks)` - 배치 자동화 실행

### 보조 함수
- `dump_ui_hierarchy()` - UI 계층 구조 덤프
- `scroll_to_comments()` - 댓글 섹션으로 스크롤
- `input_text(text)` - 텍스트 입력
- `verify_comment_posted()` - 댓글 게시 확인
- `_adb_command(command)` - ADB 명령 실행 (인코딩 처리)
- `_remove_emoji(text)` - 이모지 제거

## 파일 구조

```
phoneboard/
├── adb_youtube_comment_automation.py      # 메인 스크립트
├── 01_input/
│   ├── working_youtube_tasks.csv          # 작업 정보 (이모지 포함)
│   ├── youtube_sample.csv                 # 샘플 작업
│   └── youtube_tasks_no_emoji.csv         # 정제된 버전
├── logs/
│   └── adb_automation/
│       └── automation_*.log               # 실행 로그
└── screenshots/
    └── adb_automation/
        ├── *.png                          # 각 단계의 스크린샷
        └── ui_dump_*.xml                  # UI 계층 구조 XML
```

## 주요 개선 사항

1. **인코딩 처리**
   - 이모지 자동 제거
   - UTF-8/CP949 멀티인코딩 지원
   - Windows 환경 최적화

2. **에러 핸들링**
   - ADB 명령 타임아웃 처리
   - XML 파싱 오류 처리
   - 안정적인 폴백 메커니즘

3. **로깅 & 모니터링**
   - 상세한 실행 로그
   - 각 단계별 스크린샷
   - UI 덤프 자동 저장

## 라이선스 & 주의사항

- **교육용 & 개발용 목적**으로만 사용
- YouTube 약관 준수 필요
- 대량 자동화 시 계정 차단 위험

## 문의 & 피드백

- UI 요소 선택자 업데이트 필요
- 추가 YouTube 변형 지원 요청
- 성능 최적화 제안
