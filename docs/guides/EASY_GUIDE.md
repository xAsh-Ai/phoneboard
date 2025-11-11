# NekoBox 좌표 수집 - 쉬운 가이드

## 🎯 목적
NekoBox 앱에서 프로필을 생성하는 과정을 자동화하기 위해, 각 단계의 클릭 위치를 수집합니다.

## 📋 준비물
1. ✅ Android 핸드폰 (USB 케이블로 PC에 연결)
2. ✅ ADB 설치됨
3. ✅ NekoBox 앱 설치됨
4. ✅ USB 디버깅 활성화됨

## 🚀 빠른 시작

### 1단계: 도구 실행
```bash
python easy_collect.py
```

### 2단계: 디바이스 선택
프로그램이 자동으로 연결된 핸드폰을 찾습니다.
```
📱 디바이스 1대 발견:
  [1] 988954364953444545
✓ 사용할 디바이스: 988954364953444545
```

### 3단계: 버전 이름 입력
NekoBox의 UI 버전을 구분하기 위한 이름입니다.
```
버전 이름을 입력하세요 (예: version_1, version_2)
버전: version_1
```

### 4단계: 각 단계 수집

프로그램이 각 단계마다 물어봅니다:

#### 📝 단계 이름 선택
```
📝 이 단계는 무엇인가요?
  [1] 메뉴 열기
  [2] 프로필 추가
  [3] 서버 입력
  [4] 포트 입력
  [5] 사용자명 입력
  [6] 비밀번호 입력
  [7] 저장
  [8] 연결
  [0] 직접 입력

선택: 1
```

#### 🎯 클릭할 요소 선택
프로그램이 화면의 모든 클릭 가능한 요소를 보여줍니다:
```
🎯 클릭 가능한 요소:

  [ 0] 更多选项
  [ 1] fab
  [ 2] 添加服务器配置
  [ 3] 编辑
  [ 4] 扫描二维码

클릭할 요소 번호: 0
```

#### 👆 핸드폰에서 클릭
```
👆 화면에서 [更多选项]를 클릭하세요!
   (예상 위치: 1009, 183)

클릭 완료 후 Enter...
```

실제로 핸드폰 화면을 손으로 클릭한 다음, Enter를 누릅니다.

#### ✅ 저장 완료
```
✅ Step 1 저장 완료!

다음 단계 진행? (y/n): y
```

### 5단계: 반복
모든 단계가 완료될 때까지 4단계를 반복합니다.

### 6단계: 완료
```
=============================================================
  완료!
=============================================================

✅데이터셋 저장 완료!
📁 파일: coordinate_datasets\version_1.json
📊 총 8개 단계 수집됨
```

## 📖 상세 설명

### 왜 이렇게 하나요?

**문제**: NekoBox 앱의 UI가 2가지 버전이 있고, 각 버전마다 버튼 위치가 다릅니다.

**해결**: 각 버전별로 한 번씩 수동으로 클릭하면서 데이터를 수집하면, 나중에 자동으로 실행할 수 있습니다.

### 수집되는 정보

각 단계마다 다음 정보가 저장됩니다:

1. **클릭 위치** (좌표)
2. **요소 식별자** (resource-id, content-desc, text)
3. **검증 조건** (클릭 후 화면이 바뀌었는지)

### 예시: 프로필 생성 과정

```
Step 1: 메뉴 열기        → 우측 상단 "更多选项" 버튼 클릭
Step 2: 프로필 추가      → "添加服务器配置" 선택
Step 3: 서버 입력        → 서버 주소 입력란 클릭
Step 4: 포트 입력        → 포트 번호 입력란 클릭
Step 5: 사용자명 입력    → 사용자명 입력란 클릭
Step 6: 비밀번호 입력    → 비밀번호 입력란 클릭
Step 7: 저장            → 저장 버튼 클릭
Step 8: 연결            → 연결 버튼 클릭
```

## 🔧 문제 해결

### 디바이스가 안 보여요
```bash
# 디바이스 확인
adb devices

# USB 디버깅 다시 허용
adb kill-server
adb start-server
```

### 화면 분석 실패
- 화면이 로딩 중일 수 있습니다 → 잠시 기다린 후 재시도
- 앱이 꺼져있을 수 있습니다 → NekoBox 앱 실행 후 재시도

### 클릭 가능한 요소가 없어요
- 현재 화면이 맞는지 확인
- 팝업이나 알림이 있는지 확인
- 앱이 정상 동작 중인지 확인

## 📂 생성되는 파일

### coordinate_snapshots/
각 단계의 스크린샷과 UI 덤프:
```
step1_before.png       # Step 1 클릭 전 화면
step1_before.xml       # Step 1 클릭 전 UI 구조
step1_after.png        # Step 1 클릭 후 화면
step1_after.xml        # Step 1 클릭 후 UI 구조
...
```

### coordinate_datasets/
수집된 데이터셋:
```
version_1.json         # 버전 1 데이터셋
version_2.json         # 버전 2 데이터셋
```

## 🎓 팁

### 빠르게 수집하기
1. 미리 프로필 생성 과정을 연습해보세요
2. 각 단계를 외워두면 빠릅니다
3. 한 번에 끝까지 진행하세요 (중간에 멈추면 다시 시작)

### 정확하게 수집하기
1. 각 단계마다 화면이 완전히 로딩되기를 기다리세요
2. 정확한 요소를 선택하세요 (이름을 잘 확인)
3. 클릭 후 결과를 확인하세요 (에러가 없는지)

### 2개 버전 수집하기
```bash
# 버전 1 수집
python easy_collect.py
# version_1 입력

# 버전 2 수집 (다른 UI의 NekoBox 설치 후)
python easy_collect.py
# version_2 입력
```

## ✨ 다음 단계

수집이 완료되면:

1. **테스트 해보기**:
   ```bash
   python test_verified_automation.py
   ```

2. **실제 사용하기**:
   ```python
   from src.nekobox.verified_executor import VerifiedCoordinateExecutor

   executor = VerifiedCoordinateExecutor(device_id, logger)
   dataset = executor.load_dataset('version_1')

   profile = {
       'server': '211.254.24.43',
       'port': '4020',
       'username': 'nicegolf',
       'password': '1234'
   }

   success = executor.execute_workflow(dataset, profile)
   ```

## 📞 도움이 필요하면

1. `VERIFIED_AUTOMATION_GUIDE.md` - 상세한 기술 문서
2. `coordinate_datasets/version_1_sample.json` - 예시 데이터셋
3. GitHub Issues - 버그 리포트

---

**수고하셨습니다! 🎉**

데이터 수집이 완료되면, 이제 자동화 시스템이 여러분 대신 프로필을 생성할 수 있습니다.
