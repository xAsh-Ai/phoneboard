from __future__ import annotations
from pathlib import Path
from typing import Dict

from domain_models import DF
from ports import ReportAggregatorPort, DashboardServicePort, TunerPort, LoggerPort, ReportingError


class SimpleReportAggregator(ReportAggregatorPort):
    def aggregate(self, preprocess_df: DF, exec_df: DF) -> DF:
        # TODO: join on videoId/accountId/time
        return preprocess_df  # stub

    def stats(self, report_df: DF) -> Dict[str, Dict[str, int]]:
        # TODO: groupby(channel/status/...): counts
        return {"summary": {"success": 0, "fail": 0, "pending": 0}}


class SimpleDashboardService(DashboardServicePort):
    def __init__(self, out_dir: Path, logger: LoggerPort):
        self.out_dir = out_dir
        self.logger = logger

    def publish_csv(self, path: Path) -> None:
        self.logger.info(f"Published CSV: {path}")

    def publish_metrics(self, metrics: Dict[str, Dict[str, int]]) -> None:
        self.logger.info(f"Metrics: {metrics}")


class SimpleTuner(TunerPort):
    def __init__(self, logger: LoggerPort):
        self.logger = logger

    def tune_selectors(self, patterns: Dict[str, int]) -> None:
        # TODO: update scraping/xpath/css selectors
        self.logger.info(f"Tuned selectors: {patterns}")

    def tune_cooldowns(self, metrics: Dict[str, Dict[str, int]]) -> None:
        # TODO: adjust rate limits by account/device
        self.logger.info("Cooldowns tuned.")

    def adjust_copy_for_review(self) -> None:
        # TODO: modify text templates to avoid review/filters
        self.logger.info("Adjusted copy for review.")
