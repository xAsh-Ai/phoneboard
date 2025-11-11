"""
쿠키(Cookie)를 이용한 YouTube 인증 및 데이터 추출 테스트 스크립트

이 스크립트는 GitHub에서 널리 사용되는 패턴을 기반으로 합니다.
UI 자동화 없이, 브라우저에서 추출한 쿠키를 사용하여 로그인 상태를 인증하고
YouTube 페이지의 데이터를 가져옵니다.

실행 전 준비사항:
1. `config/youtube_config.ini` 파일 생성 및 쿠키 설정
   - 이 스크립트를 처음 실행하면 샘플 파일이 자동으로 생성됩니다.
   - 브라우저에서 YouTube 로그인 후, 개발자 도구(F12) -> 네트워크 탭에서
     'cookie' 헤더 값을 복사하여 `youtube_cookie`에 붙여넣으세요.

실행 방법:
python -m tests.laixi.test_youtube_cookie_login
"""

import sys
import asyncio
import configparser
from pathlib import Path
import httpx  # HTTP 요청을 위한 라이브러리

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.adapters.app_logger import AppLogger


class YouTubeCookieAuthenticator:
    """쿠키를 사용하여 YouTube 데이터를 가져오는 클래스"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.headers = {
            'accept-language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }

    async def get_youtube_page_data(self, url: str, cookies: str, proxy: str | None = None) -> dict:
        """
        제공된 쿠키를 사용하여 YouTube 페이지에 접근하고 데이터를 반환합니다.

        Args:
            url (str): 접근할 YouTube URL
            cookies (str): 인증에 사용할 쿠키 문자열
            proxy (str | None): 사용할 프록시 주소 (예: "http://user:pass@host:port")

        Returns:
            dict: 요청 결과 (성공 여부, 상태, 메시지, 추출된 데이터)
        """
        if not cookies or "YOUR_COOKIE_HERE" in cookies:
            self.logger.log_error("❌ 설정 파일에 YouTube 쿠키가 없습니다.")
            self.logger.log_info("   - 브라우저에서 YouTube 로그인 후 쿠키를 복사하여 'config/youtube_config.ini'에 설정해주세요.")
            return {"success": False, "status": "CONFIG_ERROR", "message": "쿠키 미설정"}

        # 헤더에 쿠키 추가
        current_headers = self.headers.copy()
        current_headers['cookie'] = cookies

        self.logger.log_info(f"🚀 쿠키를 사용하여 YouTube 데이터 요청 시작: {url}")

        try:
            async with httpx.AsyncClient(proxies=proxy, headers=current_headers, timeout=20.0, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()  # 2xx 상태 코드가 아니면 예외 발생

                html_content = response.text

                # 로그인 성공 여부 확인 (예: '로그인' 버튼이 없는 것으로 확인)
                if 'yt-spec-button-shape-next--outline' in html_content and '로그인' in html_content:
                    self.logger.log_warning("⚠️ 로그인되지 않은 상태입니다. 쿠키가 만료되었거나 잘못되었을 수 있습니다.")
                    return {"success": False, "status": "AUTH_FAILURE", "message": "로그인 실패"}

                # 로그인 성공 시, 페이지 타이틀 추출
                title_start = html_content.find('<title>') + len('<title>')
                title_end = html_content.find('</title>')
                page_title = html_content[title_start:title_end].strip()

                self.logger.log_success(f"✅ 데이터 요청 성공!")
                self.logger.log_info(f"   - 페이지 제목: {page_title}")

                return {
                    "success": True,
                    "status": "SUCCESS",
                    "message": "데이터 요청 성공",
                    "data": {
                        "title": page_title,
                        "content_length": len(html_content)
                    }
                }

        except httpx.RequestError as e:
            self.logger.log_error(f"❌ HTTP 요청 실패: {e}")
            return {"success": False, "status": "REQUEST_ERROR", "message": str(e)}
        except Exception as e:
            self.logger.log_error(f"❌ 처리 중 예외 발생: {e}")
            return {"success": False, "status": "UNKNOWN_ERROR", "message": str(e)}


def setup_config(config_path: Path):
    """테스트용 설정 파일 생성"""
    if not config_path.exists():
        config_path.parent.mkdir(exist_ok=True)
        config = configparser.ConfigParser()
        config['YouTube'] = {
            'youtube_cookie': 'YOUR_COOKIE_HERE',
            '# Instructions': 'Please log in to YouTube in your browser, then copy the "cookie" value from the network request headers and paste it here.'
        }
        config['Proxy'] = {
            'proxy_address': ''
        }
        with open(config_path, 'w', encoding='utf-8') as configfile:
            config.write(configfile)
        print(f"INFO: 샘플 설정 파일 생성: {config_path}")


async def main():
    """메인 실행 함수"""
    logger = AppLogger(log_file="youtube_cookie_test.log")
    config_path = Path("config/youtube_config.ini")

    # 1. 설정 파일 준비
    setup_config(config_path)

    # 2. 설정 파일 읽기
    config = configparser.ConfigParser()
    config.read(config_path, encoding='utf-8')

    youtube_cookie = config.get('YouTube', 'youtube_cookie', fallback='')
    proxy_address = config.get('Proxy', 'proxy_address', fallback=None)

    # 3. 인증 및 데이터 요청
    authenticator = YouTubeCookieAuthenticator(logger)
    target_url = "https://www.youtube.com"  # YouTube 메인 페이지로 테스트

    result = await authenticator.get_youtube_page_data(
        url=target_url,
        cookies=youtube_cookie,
        proxy=proxy_address
    )

    print("\n--- 최종 결과 ---")
    print(f"성공: {result['success']}")
    print(f"상태: {result['status']}")
    print(f"메시지: {result['message']}")
    if result.get('data'):
        print(f"데이터: {result['data']}")

if __name__ == "__main__":
    asyncio.run(main())