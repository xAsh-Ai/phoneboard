from __future__ import annotations
from pathlib import Path
from typing import Iterable
import pandas as pd
from domain_models import DF
from ports import MappingRepo, Joiner, LoggerPort, MappingError


class DefaultMappingRepo(MappingRepo):
    def __init__(self, campaign_path: Path, pricing_path: Path, logger: LoggerPort):
        self.campaign_path = campaign_path
        self.pricing_path = pricing_path
        self._campaign: DF | None = None
        self._pricing: DF | None = None
        self.logger = logger

    def load_campaign(self, path: Path) -> DF:
        """캠페인 매핑 파일 로드"""
        try:
            self.logger.info(f"Loading campaign mapping from {path}")
            self._campaign = pd.read_excel(path)
            self.logger.info(f"Loaded {len(self._campaign)} campaign records")
            return self._campaign
        except FileNotFoundError:
            self.logger.warning(f"Campaign file not found: {path}")
            self._campaign = pd.DataFrame()
            return self._campaign
        except Exception as e:
            self.logger.error(f"Failed to load campaign: {e}")
            raise MappingError(f"Campaign load failed: {e}")

    def load_pricing(self, path: Path) -> DF:
        """가격 매핑 파일 로드"""
        try:
            self.logger.info(f"Loading pricing mapping from {path}")
            self._pricing = pd.read_excel(path)
            self.logger.info(f"Loaded {len(self._pricing)} pricing records")
            return self._pricing
        except FileNotFoundError:
            self.logger.warning(f"Pricing file not found: {path}")
            self._pricing = pd.DataFrame()
            return self._pricing
        except Exception as e:
            self.logger.error(f"Failed to load pricing: {e}")
            raise MappingError(f"Pricing load failed: {e}")

    def reload(self) -> None:
        self.load_campaign(self.campaign_path)
        self.load_pricing(self.pricing_path)


class DefaultJoiner(Joiner):
    def __init__(self, repo: DefaultMappingRepo, logger: LoggerPort):
        self.repo = repo
        self.logger = logger

    def detect_unmapped(self, df: DF, join_keys: Iterable[str]) -> DF:
        """Left-anti join으로 매핑되지 않은 행 찾기"""
        try:
            if self.repo._campaign is None or len(self.repo._campaign) == 0:
                self.logger.warning("Campaign table is empty, all rows are unmapped")
                return df

            join_keys_list = list(join_keys)

            # Left join 후 campaign 컬럼이 null인 행만 추출
            merged = df.merge(
                self.repo._campaign,
                on=join_keys_list,
                how='left',
                indicator=True
            )

            unmapped = merged[merged['_merge'] == 'left_only'].drop(columns=['_merge'])

            if len(unmapped) > 0:
                self.logger.warning(f"Found {len(unmapped)} unmapped rows")
            else:
                self.logger.info("All rows are mapped successfully")

            return unmapped

        except Exception as e:
            self.logger.error(f"Failed to detect unmapped rows: {e}")
            return df.iloc[0:0]  # Return empty DataFrame on error

    def inner_join(self, df: DF, on_keys: Iterable[str]) -> DF:
        """캠페인 및 가격 데이터와 inner join"""
        try:
            if self.repo._campaign is None or self.repo._pricing is None:
                raise MappingError("Mapping tables not loaded")

            if len(self.repo._campaign) == 0:
                self.logger.warning("Campaign table is empty, returning original data")
                return df

            join_keys_list = list(on_keys)

            # 1단계: 캠페인 데이터와 join
            self.logger.info(f"Joining with campaign on {join_keys_list}")
            result = df.merge(
                self.repo._campaign,
                on=join_keys_list,
                how='inner'
            )
            self.logger.info(f"After campaign join: {len(result)} rows")

            # 2단계: 가격 데이터와 join (sku 기준)
            if len(self.repo._pricing) > 0 and 'sku' in result.columns:
                self.logger.info("Joining with pricing on 'sku'")
                result = result.merge(
                    self.repo._pricing,
                    on='sku',
                    how='left'  # Left join for pricing (optional)
                )
                self.logger.info(f"After pricing join: {len(result)} rows")

            self.logger.info(f"Final joined data: {len(result)} rows, {len(result.columns)} columns")
            return result

        except Exception as e:
            self.logger.error(f"Failed to join data: {e}")
            raise MappingError(f"Join failed: {e}")
