"""
Laixi API를 사용한 Google 로그인 및 YouTube 실행 테스트 스크립트

이 스크립트는 Laixi의 ExecuteAutoJs API를 활용하여 고수준으로 자동화를 수행합니다.

실행 전 준비사항:
1. Laixi 애플리케이션 실행 및 디바이스 연결
2. 테스트할 Google 계정 정보 (이메일, 비밀번호)
3. (선택) 테스트할 디바이스의 Laixi 번호 또는 ADB ID

실행 방법:
python -m tests.laixi.test_laixi_google_login
"""

import sys
import time
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.laixi.laixi_api_client import create_laixi_client, LaixiAPIClient
from src.adapters.app_logger import AppLogger


class LaixiGoogleLoginTester:
    """Laixi API를 사용하여 Google 로그인을 테스트하는 클래스"""

    def __init__(self, laixi_client: LaixiAPIClient, logger: AppLogger):
        self.laixi = laixi_client
        self.logger = logger

    def run_test(self, device_id: str, email: str, password: str):
        """
        지정된 디바이스에서 Google 로그인 및 YouTube 실행 테스트를 수행합니다.

        Args:
            device_id (str): 테스트할 디바이스의 ADB ID
            email (str): 로그인할 Google 이메일
            password (str): 로그인할 Google 비밀번호
        """
        self.logger.log_info(f"🚀 Laixi Google 로그인 테스트 시작 (대상: {device_id})")

        # 1. JavaScript 자동화 스크립트 생성
        js_script = self._create_login_script(email, password)
        self.logger.log_info("   - 자동화 JavaScript 스크립트 생성 완료")

        # 2. Laixi ExecuteAutoJs API 호출
        self.logger.log_info("   - Laixi에 스크립트 실행 요청...")
        try:
            result = self.laixi.execute_autojs_script(device_id, js_script)

            if result and result.get("success"):
                self.logger.log_success(f"✅ 테스트 성공! Laixi가 자동화를 완료했습니다.")
                self.logger.log_info(f"   - Laixi 응답: {result.get('message', 'OK')}")

                # 3. (검증) 최종 스크린샷 캡처
                self.logger.log_info("   - 결과 검증을 위해 스크린샷을 캡처합니다...")
                screenshot_path = self.laixi.capture_screenshot(device_id, "screenshots/debug", "laixi_login_success.png")
                if screenshot_path:
                    self.logger.log_success(f"   - 스크린샷 저장 완료: {screenshot_path}")
                else:
                    self.logger.log_warning("   - 스크린샷 캡처에 실패했습니다.")

            else:
                error_message = result.get('error', '알 수 없는 오류')
                self.logger.log_error(f"❌ 테스트 실패: Laixi 자동화 중 오류 발생")
                self.logger.log_error(f"   - 오류 내용: {error_message}")
                # 실패 시 스크린샷 캡처
                screenshot_path = self.laixi.capture_screenshot(device_id, "screenshots/debug", "laixi_login_failure.png")
                if screenshot_path:
                    self.logger.log_warning(f"   - 실패 시점 스크린샷 저장: {screenshot_path}")

        except Exception as e:
            self.logger.log_error(f"❌ API 호출 중 예외 발생: {e}")

    def _create_login_script(self, email: str, password: str) -> str:
        """
        Google 로그인 및 YouTube 실행을 위한 Auto.js 스크립트를 생성합니다.
        이 스크립트는 Laixi 디바이스에서 실행됩니다.
        """
        # Auto.js 스크립트 템플릿
        # 실제 환경에서는 UI 요소의 resource-id, text, desc 등을 조합하여 더 정교하게 작성해야 합니다.
        script = f"""
        // Auto.js 스크립트 시작
        console.log("Laixi: Google 로그인 자동화를 시작합니다.");

        // 0. 모든 앱 종료 및 홈으로 이동
        home();
        sleep(1000);

        // 1. Chrome 브라우저 실행
        app.launch("com.android.chrome");
        console.log("Laixi: Chrome 브라우저를 실행했습니다.");
        sleep(5000); // 페이지 로딩 대기

        // 2. Google.com으로 이동
        if (id("com.android.chrome:id/url_bar").exists()) {{
            id("com.android.chrome:id/url_bar").findOne().setText("https://accounts.google.com/signin");
            press(66, 0); // Enter 키
            console.log("Laixi: Google 로그인 페이지로 이동합니다.");
        }} else {{
            console.error("Laixi: Chrome 주소창을 찾을 수 없습니다.");
            exit();
        }}
        sleep(7000); // 페이지 로딩 대기

        // 3. 이메일 입력
        var emailField = id("identifierId").findOne(5000);
        if (emailField) {{
            emailField.setText("{email}");
            console.log("Laixi: 이메일을 입력했습니다.");
            // '다음' 버튼 클릭
            text("다음").findOne().click();
        }} else {{
            console.error("Laixi: 이메일 입력 필드를 찾을 수 없습니다.");
            exit();
        }}
        sleep(5000);

        // 4. 비밀번호 입력
        var passwordField = text("비밀번호 입력").findOne(5000);
        if (passwordField) {{
            // 비밀번호 필드는 보통 부모-자식 관계에 있으므로 더 정교한 탐색이 필요할 수 있습니다.
            passwordField.parent().child(1).setText("{password}");
            console.log("Laixi: 비밀번호를 입력했습니다.");
            // '다음' 버튼 클릭
            text("다음").findOne().click();
        }} else {{
            console.error("Laixi: 비밀번호 입력 필드를 찾을 수 없습니다.");
            exit();
        }}
        sleep(8000); // 로그인 및 동의 화면 대기

        // (선택) '동의' 또는 '나중에' 버튼 처리
        var confirmButton = textContains("동의").findOne(5000);
        if (confirmButton) {{
            confirmButton.click();
            console.log("Laixi: 동의 버튼을 클릭했습니다.");
            sleep(3000);
        }}

        // 5. YouTube 앱 실행
        console.log("Laixi: YouTube 앱을 실행합니다.");
        app.launch("com.google.android.youtube");
        sleep(5000);

        console.log("Laixi: 모든 자동화 작업이 완료되었습니다.");
        // Auto.js 스크립트 종료
        """
        return script

if __name__ == "__main__":
    # --- 테스트 설정 ---
    TEST_DEVICE_ID = "988919484344525849"  # 테스트할 디바이스의 ADB ID
    TEST_EMAIL = "your_google_email@gmail.com"  # 여기에 실제 구글 이메일 입력
    TEST_PASSWORD = "your_google_password"      # 여기에 실제 구글 비밀번호 입력
    # ---------------------

    logger = AppLogger()
    laixi_client = create_laixi_client()

    if laixi_client and laixi_client.is_available():
        tester = LaixiGoogleLoginTester(laixi_client, logger)
        tester.run_test(TEST_DEVICE_ID, TEST_EMAIL, TEST_PASSWORD)
    else:
        logger.log_error("Laixi API 서버에 연결할 수 없습니다. Laixi 앱이 실행 중인지 확인하세요.")