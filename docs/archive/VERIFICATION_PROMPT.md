# NekoBox 프로필 검증 프롬프트 (간단 버전)

## 복사해서 다른 Claude Code에 붙여넣기

```
안드로이드 디바이스 988919484344525849에서 NekoBox SOCKS5 프로필 자동 생성을 완료했어.
하지만 프로필이 제대로 생성되었는지 확인이 필요해.

## 현재 상황
- NekoBox 메인 화면에 프로필이 보임
- 화면에는 "127.0.0.1:1080"으로 표시됨
- 하지만 실제로 입력한 값은:
  * Server: 211.254.24.43
  * Port: 4020
  * Username: nicegolf
  * Password: 1234

## 확인 필요 사항
프로필이 실제로 211.254.24.43:4020으로 설정되었는지 확인해줘.

## 가능한 방법들

### 방법 1: 프로필 편집 화면 열기
```python
import uiautomator2 as u2
d = u2.connect('988919484344525849')

# 메인 화면 UI 덤프
d.dump_hierarchy()

# 편집 아이콘 찾아서 클릭
# 또는 프로필 카드 롱프레스
```

### 방법 2: 설정 파일 직접 확인
```bash
adb -s 988919484344525849 shell "find /data/data/moe.nb4a -name '*.json' 2>/dev/null"
adb -s 988919484344525849 shell "cat /data/data/moe.nb4a/files/configs/*.json 2>/dev/null"
```

### 방법 3: 프록시 연결 테스트
```bash
# NekoBox에서 프로필 활성화 후
adb -s 988919484344525849 shell "netstat -tnp | grep 4020"
```

## 요청사항
위 방법 중 하나를 사용해서 실제 프로필 설정값을 확인하고:
- ✅ SUCCESS: Server가 211.254.24.43으로 설정됨
- ❌ FAILED: 여전히 127.0.0.1 또는 다른 값

결과와 함께 어떤 방법으로 확인했는지 알려줘.

## 환경 정보
- ADB: C:\Program Files\Laixi\tools\platform-tools\adb.exe
- 디바이스: Samsung Galaxy SM-G9550, Android 9
- 화면: Portrait 1080x1920
```

---

## 더 간단한 원라인 프롬프트

```
NekoBox 앱의 SOCKS5 프로필이 211.254.24.43:4020으로 설정되었는지 확인해줘. 디바이스 988919484344525849에서 프로필 편집 화면을 열거나 설정 파일(/data/data/moe.nb4a/)을 확인해서 실제 server 값이 211.254.24.43인지 검증해줘. ADB 경로: C:\Program Files\Laixi\tools\platform-tools\adb.exe
```
