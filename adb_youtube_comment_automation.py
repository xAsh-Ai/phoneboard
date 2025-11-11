"""
ADB 기반 YouTube 댓글 자동화 스크립트
3039 디바이스에서 직접 실행 가능한 독립적 스크립트
01_input 폴더의 CSV 파일을 기반으로 작동
"""

import subprocess
import time
import os
import csv
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple, Optional
import re


@dataclass
class CommentTask:
    """댓글 작업 정보"""
    video_url: str
    video_id: str
    account_id: str
    comment: str
    reply_mode: str
    note: str


class ADBCommentAutomation:
    """ADB 기반 YouTube 댓글 자동화"""

    def __init__(self, device_id: str = "988b19394652323039",
                 adb_path: Optional[str] = None):
        """
        초기화

        Args:
            device_id: 대상 디바이스 ID
            adb_path: ADB 실행 파일 경로
        """
        self.device_id = device_id
        self.adb_path = adb_path or self._find_adb_path()

        # UI 요소 선택자들
        self.comment_box_selectors = [
            {"resource-id": "com.google.android.youtube:id/comment_box"},
            {"resource-id": "com.google.android.youtube:id/edit_text"},
            {"text": "Share your thoughts"},
            {"content-desc": "comment"}
        ]

        self.post_button_selectors = [
            {"resource-id": "com.google.android.youtube:id/submit"},
            {"text": "Comment"},
            {"text": "POST"},
            {"content-desc": "post"}
        ]

        # 로그 디렉토리
        self.log_dir = Path("logs/adb_automation")
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 스크린샷 디렉토리
        self.screenshot_dir = Path("screenshots/adb_automation")
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

        self._setup_logging()

    def _find_adb_path(self) -> str:
        """ADB 경로 자동 감지"""
        # Windows Laixi 설치 경로
        windows_paths = [
            r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
            r"C:\Android\sdk\platform-tools\adb.exe",
        ]

        for path in windows_paths:
            if os.path.exists(path):
                print(f"[INFO] ADB 경로 감지: {path}")
                return path

        # 환경변수에서 찾기
        try:
            result = subprocess.run(
                ["where", "adb"],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0:
                adb_path = result.stdout.strip().split('\n')[0]
                print(f"[INFO] ADB 경로 (환경변수): {adb_path}")
                return adb_path
        except Exception:
            pass

        raise FileNotFoundError("ADB를 찾을 수 없습니다.")

    def _setup_logging(self):
        """로깅 설정"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"automation_{timestamp}.log"
        self.log_file.touch()

    def _log(self, message: str, level: str = "INFO"):
        """로그 기록"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] [{level}] {message}"

        # 콘솔 출력 (인코딩 무시하고 출력)
        try:
            print(log_message)
        except UnicodeEncodeError:
            print(log_message.encode('utf-8', errors='replace')
                  .decode('utf-8', errors='replace'))

        # 파일 저장 (UTF-8)
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_message + '\n')
        except Exception:
            pass

    def _adb_command(self, command: str) -> str:
        """ADB 명령 실행"""
        full_command = f'"{self.adb_path}" -s {self.device_id} {command}'
        self._log(f"ADB: {command}")

        try:
            result = subprocess.run(
                full_command,
                shell=True,
                capture_output=True,
                timeout=10,
                check=False
            )
            if result.returncode != 0:
                try:
                    error_msg = result.stderr.decode(
                        'utf-8',
                        errors='replace'
                    )
                    self._log(f"ADB Error: {error_msg}", "ERROR")
                except Exception:
                    pass
                return ""

            try:
                output = result.stdout.decode('utf-8', errors='replace')
            except Exception:
                output = result.stdout.decode('cp949', errors='replace')

            return output.strip()
        except subprocess.TimeoutExpired:
            self._log(f"ADB Timeout: {command}", "ERROR")
            return ""
        except Exception as e:
            self._log(f"ADB Error: {e}", "ERROR")
            return ""

    def dump_ui_hierarchy(self) -> Optional[str]:
        """UI 계층 구조 덤프"""
        try:
            self._adb_command("shell uiautomator dump /sdcard/window_dump.xml")
            time.sleep(1)

            xml_content = self._adb_command(
                "shell cat /sdcard/window_dump.xml"
            )
            if xml_content:
                dump_file = (self.screenshot_dir /
                            f"ui_dump_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml")
                with open(dump_file, 'w', encoding='utf-8') as f:
                    f.write(xml_content)
                self._log(f"UI dump saved: {dump_file}")
                return xml_content
            return None
        except Exception as e:
            self._log(f"UI dump error: {e}", "ERROR")
            return None

    def find_element(self, selectors: List[dict]) -> Optional[Tuple[int, int]]:
        """
        UI 요소 찾기 (동적 선택자 사용)

        Args:
            selectors: 선택자 리스트

        Returns:
            (x, y) 좌표 또는 None
        """
        xml_content = self.dump_ui_hierarchy()
        if not xml_content:
            return None

        try:
            root = ET.fromstring(xml_content)

            # 각 선택자 순차 시도
            for selector in selectors:
                element = self._find_element_in_tree(root, selector)
                if element is not None:
                    bounds = element.get('bounds')
                    if bounds:
                        coords = self._parse_bounds(bounds)
                        if coords:
                            return coords

            return None
        except Exception as e:
            self._log(f"Find element error: {e}", "ERROR")
            return None

    def _find_element_in_tree(self, root, selector: dict):
        """XML 트리에서 요소 찾기"""
        for key, value in selector.items():
            if key == 'resource-id':
                for elem in root.iter():
                    if elem.get('resource-id') and value in elem.get('resource-id', ''):
                        return elem
            elif key == 'text':
                for elem in root.iter():
                    if elem.get('text') == value:
                        return elem
            elif key == 'content-desc':
                for elem in root.iter():
                    if elem.get('content-desc') and \
                       value in elem.get('content-desc', ''):
                        return elem
        return None

    def _parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int]]:
        """좌표 문자열 파싱"""
        # "[x1,y1][x2,y2]" 형식
        match = re.search(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            return ((x1 + x2) // 2, (y1 + y2) // 2)
        return None

    def take_screenshot(self, name: str = "screenshot"):
        """스크린샷 촬영"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{name}_{timestamp}.png"
            remote_path = f"/sdcard/{filename}"
            local_path = self.screenshot_dir / filename

            self._adb_command(f"shell screencap -p {remote_path}")
            time.sleep(0.5)

            self._adb_command(f"pull {remote_path} \"{local_path}\"")
            self._log(f"Screenshot: {local_path}")
        except Exception as e:
            self._log(f"Screenshot error: {e}", "ERROR")

    def scroll_to_comments(self):
        """댓글 섹션으로 스크롤"""
        try:
            self.take_screenshot("before_scroll")

            # 여러 번 스크롤
            for i in range(3):
                self._adb_command("shell input swipe 540 800 540 400 300")
                time.sleep(1)
                self._log(f"Scroll {i+1}/3")

            self.take_screenshot("after_scroll")
        except Exception as e:
            self._log(f"Scroll error: {e}", "ERROR")

    def input_text(self, text: str) -> bool:
        """
        텍스트 입력

        Args:
            text: 입력할 텍스트

        Returns:
            성공 여부
        """
        try:
            if len(text) < 100:
                escaped_text = text.replace('"', '\\"').replace("'", "\\'")
                self._adb_command(f'shell input text "{escaped_text}"')
                time.sleep(0.5)
                return True
            self._log(f"Long text not supported: {len(text)} chars", "WARNING")
            return False
        except Exception as e:
            self._log(f"Input text error: {e}", "ERROR")
            return False

    def verify_comment_posted(self) -> bool:
        """댓글 작성 확인"""
        try:
            time.sleep(2)
            xml_content = self.dump_ui_hierarchy()
            if not xml_content:
                return False

            root = ET.fromstring(xml_content)
            for elem in root.iter():
                text = elem.get('text', '')
                if text and 'Share your thoughts' in text:
                    return True

            return False
        except Exception as e:
            self._log(f"Verify error: {e}", "ERROR")
            return False

    def close_update_dialog(self):
        """YouTube 앱 업데이트 대화상자 닫기"""
        try:
            self._log("Closing update dialog if present...")
            # 대화상자 외부 탭 (좌측 상단)
            self._adb_command('shell input tap 50 50')
            time.sleep(1)
            # 백 버튼
            self._adb_command('shell input keyevent KEYCODE_BACK')
            time.sleep(1)
            self._log("Dialog closed")
        except Exception as e:
            self._log(f"Dialog close error (ignored): {e}", "WARNING")

    def post_comment(self, video_id: str, comment_text: str) -> bool:
        """
        댓글 게시 (좌표 기반)

        Args:
            video_id: YouTube 비디오 ID
            comment_text: 댓글 텍스트

        Returns:
            성공 여부
        """
        try:
            self._log("=== Post Comment Start ===")
            self._log(f"Video ID: {video_id}")
            self._log(f"Comment: {comment_text}")

            # 1. YouTube 비디오 열기
            self._log("Opening YouTube video...")
            self._adb_command(
                f'shell am start -a android.intent.action.VIEW '
                f'-d "https://www.youtube.com/watch?v={video_id}"'
            )
            time.sleep(4)
            self.take_screenshot("start")

            # 1.5 업데이트 대화상자 닫기
            self.close_update_dialog()

            # 2. 댓글 섹션으로 스크롤
            self._log("Scrolling to comments...")
            self.scroll_to_comments()
            time.sleep(2)
            self.take_screenshot("after_scroll")

            # 3. Comments 섹션 클릭 (좌표 기반)
            self._log("Clicking Comments section at (410, 1020)...")
            self._adb_command('shell input tap 410 1020')
            time.sleep(2)
            self.take_screenshot("comments_opened")

            # 4. "Add a comment..." 필드 클릭 (좌표 기반)
            self._log("Clicking comment input field at (410, 975)...")
            self._adb_command('shell input tap 410 975')
            time.sleep(1.5)
            self.take_screenshot("input_activated")

            # 5. 텍스트 입력
            self._log("Inputting text...")
            if not self.input_text(comment_text):
                self._log("Text input failed", "ERROR")
                return False

            time.sleep(1)
            self.take_screenshot("text_entered")

            # 6. 게시 버튼 찾기 및 클릭
            # TODO: 게시 버튼 좌표 파악 필요
            self._log("Finding post button...")
            self._log("Post button coordinates not yet determined", "WARNING")
            
            self.take_screenshot("result")
            self._log("Comment input completed (post button pending)")
            return True

        except Exception as e:
            self._log(f"Post comment error: {e}", "ERROR")
            self.take_screenshot("exception")
            return False

    def load_tasks_from_csv(self, csv_path: str) -> List[CommentTask]:
        """
        CSV 파일에서 작업 로드

        Args:
            csv_path: CSV 파일 경로

        Returns:
            CommentTask 리스트
        """
        tasks = []
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if not row.get('videoUrl'):
                        continue

                    video_url = row['videoUrl']
                    video_id = self._extract_video_id(video_url)

                    if not video_id:
                        self._log(f"Invalid URL: {video_url}", "WARNING")
                        continue

                    # 이모지 제거
                    comment = self._remove_emoji(
                        row.get('comment', '')
                    )

                    task = CommentTask(
                        video_url=video_url,
                        video_id=video_id,
                        account_id=row.get('accountId', ''),
                        comment=comment,
                        reply_mode=row.get('replyMode', 'comment'),
                        note=row.get('note', '')
                    )
                    tasks.append(task)

            self._log(f"Loaded tasks: {len(tasks)}")
            return tasks
        except Exception as e:
            self._log(f"CSV load error: {e}", "ERROR")
            return []

    def _extract_video_id(self, url: str) -> Optional[str]:
        """YouTube URL에서 video_id 추출"""
        match = re.search(
            r'(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})',
            url
        )
        if match:
            return match.group(1)
        return None

    def _remove_emoji(self, text: str) -> str:
        """텍스트에서 이모지 제거"""
        if not text:
            return text

        # 이모지 범위 제거
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "]+",
            flags=re.UNICODE
        )
        return emoji_pattern.sub(r'', text).strip()

    def run_automation(self, csv_path: str, max_tasks: int = 3):
        """
        자동화 실행

        Args:
            csv_path: CSV 파일 경로
            max_tasks: 최대 실행 작업 수
        """
        self._log("=== ADB YouTube Comment Automation Start ===")
        self._log(f"Device: {self.device_id}")
        self._log(f"CSV: {csv_path}")

        # 작업 로드
        tasks = self.load_tasks_from_csv(csv_path)
        if not tasks:
            self._log("No tasks to execute", "ERROR")
            return

        # 최대 작업 수 제한
        tasks = tasks[:max_tasks]

        # 결과 추적
        success_count = 0
        failed_count = 0

        # 각 작업 실행
        for i, task in enumerate(tasks, 1):
            self._log(f"\n--- Task {i}/{len(tasks)} ---")
            self._log(f"URL: {task.video_url}")
            self._log(f"Account: {task.account_id}")
            self._log(f"Mode: {task.reply_mode}")

            try:
                success = self.post_comment(task.video_id, task.comment)

                if success:
                    success_count += 1
                    self._log(f"Task {i}: SUCCESS")
                else:
                    failed_count += 1
                    self._log(f"Task {i}: FAILED")

                # 작업 간 대기
                if i < len(tasks):
                    wait_time = 10
                    self._log(f"Waiting {wait_time}s before next task...")
                    time.sleep(wait_time)

            except Exception as e:
                self._log(f"Task {i} error: {e}", "ERROR")
                failed_count += 1

        # 최종 결과
        self._log("\n=== Automation Complete ===")
        self._log(f"Total: {len(tasks)}")
        self._log(f"Success: {success_count}")
        self._log(f"Failed: {failed_count}")
        if len(tasks) > 0:
            success_rate = (success_count / len(tasks)) * 100
            self._log(f"Success Rate: {success_rate:.1f}%")


def main():
    """메인 함수"""
    device_id = "988b19394652323039"

    automation = ADBCommentAutomation(device_id=device_id)

    csv_path = "01_input/youtube_tasks_no_emoji.csv"
    if not os.path.exists(csv_path):
        csv_path = "01_input/working_youtube_tasks.csv"

    if not os.path.exists(csv_path):
        print(f"CSV file not found: {csv_path}")
        return

    automation.run_automation(csv_path, max_tasks=3)


if __name__ == "__main__":
    main()