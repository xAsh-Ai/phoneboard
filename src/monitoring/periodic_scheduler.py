"""
Periodic Scheduler
주기적으로 프로필 건강 체크를 실행하는 스케줄러
"""

import schedule
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import json

from .profile_health_checker import ProfileHealthChecker


class PeriodicProfileScheduler:
    """주기적 프로필 건강 체크 스케줄러"""

    def __init__(
        self,
        check_interval_hours: int = 24,
        profile_config: dict = None,
        log_dir: str = "logs",
        enable_logging: bool = True
    ):
        """
        Args:
            check_interval_hours: 검증 주기 (시간 단위, 기본 24시간)
            profile_config: 프로필 설정
            log_dir: 로그 저장 디렉토리
            enable_logging: 로깅 활성화 여부
        """
        self.check_interval_hours = check_interval_hours
        self.profile_config = profile_config or {
            'server': '211.254.24.43',
            'port': 4020,
            'username': 'nicegolf',
            'password': '1234'
        }
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        # 로깅 설정
        if enable_logging:
            self._setup_logging()

        # Health checker 초기화
        self.checker = ProfileHealthChecker(profile_config=self.profile_config)

        # 통계
        self.stats = {
            'total_runs': 0,
            'last_run': None,
            'last_healthy_count': 0,
            'last_missing_count': 0,
            'last_restored_count': 0,
            'total_restored': 0
        }

    def _setup_logging(self):
        """로깅 설정"""
        log_file = self.log_dir / f"scheduler_{datetime.now().strftime('%Y%m%d')}.log"

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)

    def _save_result(self, results: dict):
        """검증 결과를 JSON으로 저장"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        result_file = self.log_dir / f"health_check_{timestamp}.json"

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        self.logger.info(f"Results saved to {result_file}")

    def run_scheduled_check(self):
        """예약된 건강 체크 실행"""
        try:
            self.logger.info("=" * 80)
            self.logger.info(f"Starting scheduled health check (Run #{self.stats['total_runs'] + 1})")
            self.logger.info("=" * 80)

            # 건강 체크 실행
            results = self.checker.run_health_check(auto_restore=True)

            # 통계 업데이트
            self.stats['total_runs'] += 1
            self.stats['last_run'] = results['timestamp']
            self.stats['last_healthy_count'] = len(results['healthy'])
            self.stats['last_missing_count'] = len(results['missing'])
            self.stats['last_restored_count'] = len(results['restored'])
            self.stats['total_restored'] += len(results['restored'])

            # 결과 저장
            self._save_result(results)

            # 로깅
            self.logger.info(f"Health check completed:")
            self.logger.info(f"  - Healthy: {len(results['healthy'])}/{results['total_devices']}")
            self.logger.info(f"  - Missing: {len(results['missing'])}/{results['total_devices']}")
            self.logger.info(f"  - Restored: {len(results['restored'])}")
            self.logger.info(f"  - Failed: {len(results['failed_restore'])}")

            # 경고 출력
            if results['failed_restore']:
                self.logger.warning(f"Failed to restore {len(results['failed_restore'])} device(s):")
                for device_id in results['failed_restore']:
                    self.logger.warning(f"  - {device_id}")

        except Exception as e:
            self.logger.error(f"Scheduled check failed: {e}", exc_info=True)

    def start(self, run_immediately: bool = True):
        """
        스케줄러 시작

        Args:
            run_immediately: True면 시작 즉시 1회 실행
        """
        self.logger.info("=" * 80)
        self.logger.info("PROFILE HEALTH SCHEDULER STARTING")
        self.logger.info("=" * 80)
        self.logger.info(f"Check interval: Every {self.check_interval_hours} hours")
        self.logger.info(f"Profile config: {self.profile_config['server']}:{self.profile_config['port']}")
        self.logger.info(f"Log directory: {self.log_dir.absolute()}")
        self.logger.info("=" * 80)

        # 스케줄 등록
        schedule.every(self.check_interval_hours).hours.do(self.run_scheduled_check)

        # 즉시 실행
        if run_immediately:
            self.logger.info("Running initial health check...")
            self.run_scheduled_check()

        # 다음 실행 시간 출력
        next_run = schedule.next_run()
        self.logger.info(f"Next scheduled run: {next_run}")

        # 메인 루프
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 1분마다 체크

        except KeyboardInterrupt:
            self.logger.info("\n" + "=" * 80)
            self.logger.info("SCHEDULER STOPPED BY USER")
            self.logger.info("=" * 80)
            self.print_stats()

    def print_stats(self):
        """통계 출력"""
        self.logger.info("\n[SCHEDULER STATISTICS]")
        self.logger.info(f"  Total runs: {self.stats['total_runs']}")
        self.logger.info(f"  Last run: {self.stats['last_run']}")
        self.logger.info(f"  Last healthy: {self.stats['last_healthy_count']}")
        self.logger.info(f"  Last missing: {self.stats['last_missing_count']}")
        self.logger.info(f"  Last restored: {self.stats['last_restored_count']}")
        self.logger.info(f"  Total restored (all time): {self.stats['total_restored']}")


def main():
    """CLI 실행"""
    import argparse

    parser = argparse.ArgumentParser(description='Periodic Profile Health Scheduler')
    parser.add_argument('--interval', type=int, default=24,
                        help='Check interval in hours (default: 24)')
    parser.add_argument('--no-immediate', action='store_true',
                        help='Skip immediate check on startup')
    parser.add_argument('--server', default='211.254.24.43',
                        help='SOCKS5 server IP')
    parser.add_argument('--port', type=int, default=4020,
                        help='SOCKS5 server port')
    parser.add_argument('--username', default='nicegolf',
                        help='SOCKS5 username')
    parser.add_argument('--password', default='1234',
                        help='SOCKS5 password')
    parser.add_argument('--log-dir', default='logs',
                        help='Log directory (default: logs)')

    args = parser.parse_args()

    profile_config = {
        'server': args.server,
        'port': args.port,
        'username': args.username,
        'password': args.password
    }

    scheduler = PeriodicProfileScheduler(
        check_interval_hours=args.interval,
        profile_config=profile_config,
        log_dir=args.log_dir
    )

    scheduler.start(run_immediately=not args.no_immediate)


if __name__ == '__main__':
    main()
