from __future__ import annotations
import re
import time
from pathlib import Path
from typing import Dict, Iterable
from urllib.parse import urlparse, parse_qs

import pandas as pd
import requests
from bs4 import BeautifulSoup

from domain_models import DF, Status, VisibilityResult
from ports import (
    SheetLoader, SchemaValidator, VideoIdService, VisibilityService,
    PreprocessReporterPort, LoggerPort, ValidationError, PreprocessError
)


class DefaultSheetLoader(SheetLoader):
    def load_all(self, input_dir: Path) -> Dict[str, DF]:
        """Excel/CSV 파일들을 스캔하고 로딩"""
        if not input_dir.exists():
            raise PreprocessError(f"Input directory not found: {input_dir}")
        
        result = {}
        
        # Excel 파일들 스캔
        for file_path in input_dir.glob("*.xlsx"):
            try:
                df = pd.read_excel(file_path)
                channel_name = file_path.stem.lower()
                result[channel_name] = df
            except Exception as e:
                raise PreprocessError(f"Failed to load {file_path}: {e}") from e
        
        # CSV 파일들 스캔
        for file_path in input_dir.glob("*.csv"):
            try:
                df = pd.read_csv(file_path, encoding='utf-8-sig')
                channel_name = file_path.stem.lower()
                result[channel_name] = df
            except Exception as e:
                raise PreprocessError(f"Failed to load {file_path}: {e}") from e
        
        if not result:
            raise PreprocessError(f"No Excel or CSV files found in {input_dir}")
        
        return result


class DefaultSchemaValidator(SchemaValidator):
    def __init__(self, required: Dict[str, Iterable[str]]):
        self.required = {k: set(v) for k, v in required.items()}

    def validate(self, channel: str, df: DF):
        missing = self.required.get(channel, set()) - set(getattr(df, "columns", []))
        return (len(missing) == 0, [f"[{channel}] missing: {sorted(missing)}"] if missing else [])


class DefaultVideoIdService(VideoIdService):
    def __init__(self):
        # YouTube URL 패턴들
        self.patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
        ]
    
    def parse(self, url: str) -> str:
        """YouTube URL에서 video ID 추출"""
        if not url or not isinstance(url, str):
            return ""
        
        # 각 패턴으로 시도
        for pattern in self.patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        # URL 파싱으로 시도
        try:
            parsed = urlparse(url)
            if 'youtube.com' in parsed.netloc:
                query_params = parse_qs(parsed.query)
                if 'v' in query_params:
                    return query_params['v'][0]
            elif 'youtu.be' in parsed.netloc:
                return parsed.path.lstrip('/')
        except (ValueError, KeyError):
            pass
        
        return ""

    def attach_ids(self, df: DF, url_col: str = "videoUrl") -> DF:
        """DataFrame에 videoId 컬럼 추가"""
        if url_col not in df.columns:
            raise ValidationError(f"Column '{url_col}' not found in DataFrame")
        
        df = df.copy()
        df['videoId'] = df[url_col].apply(self.parse)
        
        # 빈 video ID 제거
        invalid_count = (df['videoId'] == "").sum()
        if invalid_count > 0:
            print(f"Warning: {invalid_count} rows with invalid YouTube URLs removed")
            df = df[df['videoId'] != ""]
        
        return df

    def dedupe(self, df: DF, keys: Iterable[str]) -> DF:
        """중복 제거"""
        keys_list = list(keys)
        
        # 필요한 컬럼들이 존재하는지 확인
        missing_cols = [col for col in keys_list if col not in df.columns]
        if missing_cols:
            raise ValidationError(f"Columns not found for deduplication: {missing_cols}")
        
        before_count = len(df)
        df_deduped = df.drop_duplicates(subset=keys_list, keep='first')
        after_count = len(df_deduped)
        
        if before_count != after_count:
            print(f"Removed {before_count - after_count} duplicate rows")
        
        return df_deduped


class DefaultVisibilityService(VisibilityService):
    def __init__(self, rate_limit_delay: float = 1.0):
        self.rate_limit_delay = rate_limit_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def check(self, video_id: str) -> VisibilityResult:
        """YouTube 영상 상태 및 댓글 가능 여부 체크"""
        if not video_id:
            return VisibilityResult(video_id=video_id, status=Status.VIDEO_UNAVAILABLE, raw="Empty video ID")
        
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        try:
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            response = self.session.get(url, timeout=10)
            
            # HTTP 상태 코드 체크
            if response.status_code == 429:
                return VisibilityResult(video_id=video_id, status=Status.RETRYABLE_ERROR, raw="Rate limited")
            elif response.status_code == 404:
                return VisibilityResult(video_id=video_id, status=Status.VIDEO_UNAVAILABLE, raw="Video not found")
            elif response.status_code != 200:
                return VisibilityResult(video_id=video_id, status=Status.RETRYABLE_ERROR, raw=f"HTTP {response.status_code}")
            
            # HTML 파싱
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 비공개/삭제된 영상 체크
            if self._is_unavailable(soup, response.text):
                return VisibilityResult(video_id=video_id, status=Status.VIDEO_UNAVAILABLE, raw="Video unavailable")
            
            # 댓글 비활성화 체크
            if self._are_comments_disabled(soup, response.text):
                return VisibilityResult(video_id=video_id, status=Status.COMMENTS_DISABLED, raw="Comments disabled")
            
            # 보류/검열 상태 체크 (휴리스틱)
            if self._is_held_for_review(soup, response.text):
                return VisibilityResult(video_id=video_id, status=Status.HELD_FOR_REVIEW, raw="Likely held for review")
            
            # 정상 상태
            return VisibilityResult(video_id=video_id, status=Status.VISIBLE, raw="Video accessible with comments enabled")
            
        except requests.exceptions.Timeout:
            return VisibilityResult(video_id=video_id, status=Status.RETRYABLE_ERROR, raw="Request timeout")
        except requests.exceptions.RequestException as e:
            return VisibilityResult(video_id=video_id, status=Status.RETRYABLE_ERROR, raw=f"Network error: {e}")
        except Exception as e:
            return VisibilityResult(video_id=video_id, status=Status.RETRYABLE_ERROR, raw=f"Unexpected error: {e}")
    
    def _is_unavailable(self, soup: BeautifulSoup, html: str) -> bool:
        """비공개/삭제된 영상 감지"""
        # 일반적인 비공개/삭제 메시지들
        unavailable_indicators = [
            "This video is unavailable",
            "Video unavailable",
            "Private video",
            "This video is private",
            "This video has been removed",
            "playabilityStatus.*UNPLAYABLE",
            "playabilityStatus.*LOGIN_REQUIRED",
            "playabilityStatus.*ERROR"
        ]
        
        for indicator in unavailable_indicators:
            if re.search(indicator, html, re.IGNORECASE):
                return True
        
        # 특정 CSS 클래스나 요소 체크
        error_elements = soup.find_all(['div', 'span'], class_=re.compile(r'error|unavailable|private', re.I))
        return len(error_elements) > 0
    
    def _are_comments_disabled(self, soup: BeautifulSoup, html: str) -> bool:
        """댓글 비활성화 감지"""
        # 댓글 비활성화 메시지들
        disabled_indicators = [
            "Comments are turned off",
            "Comments are disabled",
            "commentsDisabled.*true",
            "Comments have been turned off",
            "댓글이 사용 중지"
        ]
        
        for indicator in disabled_indicators:
            if re.search(indicator, html, re.IGNORECASE):
                return True
        
        # 댓글 섹션이 아예 없는 경우
        comments_section = soup.find('div', {'id': 'comments'})
        if not comments_section:
            # 하지만 이것만으로는 확실하지 않으므로 다른 지표도 확인
            return "comments" not in html.lower()
        
        return False
    
    def _is_held_for_review(self, _soup: BeautifulSoup, html: str) -> bool:
        """보류/검열 상태 감지 (휴리스틱)"""
        # 이는 완전히 정확하지 않을 수 있지만, 일반적인 패턴들
        review_indicators = [
            "under review",
            "being reviewed",
            "community guidelines",
            "restricted mode",
            "age-restricted"
        ]
        
        for indicator in review_indicators:
            if re.search(indicator, html, re.IGNORECASE):
                return True
        
        return False


class PreprocessPipeline:
    """A단계: 로드 → 스키마검증 → ID부착/중복제거 → 노출상태 확인 → 리포트/필터링"""
    def __init__(
        self,
        loader: SheetLoader,
        validator: SchemaValidator,
        vid_service: VideoIdService,
        visibility: VisibilityService,
        reporter: PreprocessReporterPort,
        logger: LoggerPort,
    ):
        self.loader = loader
        self.validator = validator
        self.vid = vid_service
        self.visibility = visibility
        self.reporter = reporter
        self.logger = logger

    def run(self, input_dir: Path) -> DF:
        try:
            # 1. 파일 로딩
            self.logger.info("Loading input files...")
            dfs = self.loader.load_all(input_dir)
            
            # 2. 스키마 검증 및 ID 부착
            for ch, df in dfs.items():
                self.logger.info(f"Processing channel: {ch}")
                
                # 스키마 검증
                ok, errs = self.validator.validate(ch, df)
                if not ok:
                    for e in errs:
                        self.logger.error(e)
                    raise ValidationError("; ".join(errs))
                
                # YouTube ID 부착 및 중복 제거
                df_with_ids = self.vid.attach_ids(df)
                df_deduped = self.vid.dedupe(df_with_ids, keys=["videoId", "accountId", "comment"])
                dfs[ch] = df_deduped

            # 3. 데이터 병합
            merged = self._concat(dfs)
            self.logger.info(f"Merged {len(merged)} rows from {len(dfs)} channels")
            
            # 4. 가시성 체크 (배치 처리)
            if len(merged) > 0:
                self.logger.info("Checking video visibility...")
                merged = self._apply_visibility_check(merged)
            
            # 5. 리포트 생성
            self.reporter.publish_dashboard(merged)
            self.logger.info("Preprocessing completed successfully")
            
            return merged
            
        except Exception as e:
            self.logger.error(f"Preprocess failed: {e}")
            raise PreprocessError(str(e)) from e
    
    def _apply_visibility_check(self, df: DF) -> DF:
        """가시성 체크를 배치로 적용"""
        df = df.copy()
        
        # 고유한 video ID들만 체크
        unique_video_ids = df['videoId'].unique()
        self.logger.info(f"Checking visibility for {len(unique_video_ids)} unique videos")
        
        # 가시성 체크 결과 저장
        visibility_results = {}
        for i, video_id in enumerate(unique_video_ids):
            if i % 10 == 0:  # 진행상황 로그
                self.logger.info(f"Checked {i}/{len(unique_video_ids)} videos")
            
            result = self.visibility.check(video_id)
            visibility_results[video_id] = result
        
        # 결과를 DataFrame에 적용
        df['visibility_status'] = df['videoId'].map(lambda vid: visibility_results.get(vid, VisibilityResult(vid, Status.RETRYABLE_ERROR, "Unknown")).status)
        df['visibility_raw'] = df['videoId'].map(lambda vid: visibility_results.get(vid, VisibilityResult(vid, Status.RETRYABLE_ERROR, "Unknown")).raw)
        
        # 통계 로그
        status_counts = df['visibility_status'].value_counts()
        self.logger.info(f"Visibility check results: {status_counts.to_dict()}")
        
        return df

    def _concat(self, dfs: Dict[str, DF]) -> DF:
        """여러 채널의 DataFrame을 병합"""
        if not dfs:
            return pd.DataFrame()
        
        if len(dfs) == 1:
            return list(dfs.values())[0]
        
        # 모든 DataFrame을 병합하고 채널 정보 추가
        combined_dfs = []
        for channel_name, df in dfs.items():
            df_copy = df.copy()
            df_copy['channel'] = channel_name
            combined_dfs.append(df_copy)
        
        return pd.concat(combined_dfs, ignore_index=True)
