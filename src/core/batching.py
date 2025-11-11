from __future__ import annotations
import uuid
from typing import Dict, List

import pandas as pd

from domain_models import DF, Task, TaskMode
from ports import LoggerPort


class TaskBatcher:
    def __init__(self, logger: LoggerPort, max_tasks_per_device: int = 50):
        self.logger = logger
        self.max_tasks_per_device = max_tasks_per_device
        # 동적 디바이스 풀 (실제 연결된 디바이스에 맞춰 조정됨)
        self.device_pool = ["DEVICE-1", "DEVICE-2", "DEVICE-3"]

    def set_device_pool(self, device_ids: List[str]):
        """실제 연결된 디바이스 목록으로 업데이트"""
        if device_ids:
            self.device_pool = device_ids
            self.logger.info(f"Updated device pool: {self.device_pool}")
    
    def create(self, df: DF) -> Dict[str, List[Task]]:
        """
        DataFrame의 각 행을 Task로 변환하고 디바이스별로 분배
        """
        if len(df) == 0:
            self.logger.warning("Empty DataFrame provided to TaskBatcher")
            return {device_id: [] for device_id in self.device_pool}
        
        # 디바이스별 태스크 맵 초기화
        device_map: Dict[str, List[Task]] = {device_id: [] for device_id in self.device_pool}
        
        # DataFrame의 각 행을 Task로 변환
        tasks = []
        for idx, row in df.iterrows():
            try:
                task = self._create_task_from_row(row, idx)
                tasks.append(task)
            except Exception as e:
                self.logger.error(f"Failed to create task from row {idx}: {e}")
                continue
        
        # 계정별로 그룹화 (같은 계정의 작업은 같은 디바이스에 할당)
        account_groups = self._group_by_account(tasks)
        
        # 디바이스별로 분배
        device_assignments = self._assign_to_devices(account_groups)
        
        # 최종 분배
        for device_id, task_list in device_assignments.items():
            device_map[device_id] = task_list
        
        total_tasks = sum(len(v) for v in device_map.values())
        self.logger.info(f"Created {total_tasks} tasks distributed across {len(device_map)} devices")
        
        # 디바이스별 통계 로그
        for device_id, task_list in device_map.items():
            if task_list:
                accounts = set(task.account_id for task in task_list)
                self.logger.info(f"{device_id}: {len(task_list)} tasks, {len(accounts)} accounts")
        
        return device_map
    
    def _create_task_from_row(self, row, idx: int) -> Task:
        """DataFrame 행에서 Task 객체 생성"""
        
        # 필수 컬럼 확인
        required_cols = ['videoId', 'accountId', 'comment']
        for col in required_cols:
            if col not in row or pd.isna(row[col]):
                raise ValueError(f"Missing required column: {col}")
        
        # replyMode에 따른 TaskMode 결정
        reply_mode = str(row.get('replyMode', 'COMMENT')).upper()
        if reply_mode == 'REPLY_ALL':
            mode = TaskMode.REPLY_ALL
        elif reply_mode == 'REPLY_TARGETED':
            mode = TaskMode.REPLY_TARGETED
        else:
            mode = TaskMode.COMMENT
        
        # payload 구성
        payload = {
            'comment': str(row['comment']),
            'note': str(row.get('note', '')),
        }
        
        # REPLY 모드의 경우 추가 정보
        if mode == TaskMode.REPLY_ALL:
            payload['reply'] = payload['comment']  # 댓글 내용을 답글로 사용
        elif mode == TaskMode.REPLY_TARGETED:
            payload['reply'] = payload['comment']
            payload['matcher'] = {'keyword': row.get('target_keyword', '')}  # 타겟 매칭 조건
        
        return Task(
            id=f"task_{uuid.uuid4().hex[:8]}_{idx}",
            video_id=str(row['videoId']),
            account_id=str(row['accountId']),
            mode=mode,
            payload=payload
        )
    
    def _group_by_account(self, tasks: List[Task]) -> Dict[str, List[Task]]:
        """계정별로 태스크 그룹화"""
        account_groups = {}
        for task in tasks:
            account_id = task.account_id
            if account_id not in account_groups:
                account_groups[account_id] = []
            account_groups[account_id].append(task)
        
        self.logger.info(f"Grouped tasks by {len(account_groups)} accounts")
        return account_groups
    
    def _assign_to_devices(self, account_groups: Dict[str, List[Task]]) -> Dict[str, List[Task]]:
        """계정 그룹을 디바이스별로 분배"""
        device_assignments = {device_id: [] for device_id in self.device_pool}
        device_loads = {device_id: 0 for device_id in self.device_pool}
        
        # 계정별 태스크 수로 정렬 (큰 것부터)
        sorted_accounts = sorted(account_groups.items(), key=lambda x: len(x[1]), reverse=True)
        
        for account_id, tasks in sorted_accounts:
            # 가장 부하가 적은 디바이스 선택
            target_device = min(device_loads.keys(), key=lambda d: device_loads[d])
            
            # 최대 태스크 수 제한 확인
            if device_loads[target_device] + len(tasks) <= self.max_tasks_per_device:
                device_assignments[target_device].extend(tasks)
                device_loads[target_device] += len(tasks)
                self.logger.debug(f"Assigned account {account_id} ({len(tasks)} tasks) to {target_device}")
            else:
                # 태스크를 여러 디바이스에 분할
                self._split_tasks_across_devices(tasks, device_assignments, device_loads)
        
        return device_assignments
    
    def _split_tasks_across_devices(self, tasks: List[Task], device_assignments: Dict[str, List[Task]], device_loads: Dict[str, int]):
        """큰 계정의 태스크를 여러 디바이스에 분할"""
        remaining_tasks = tasks.copy()
        
        while remaining_tasks:
            # 가장 부하가 적은 디바이스 선택
            target_device = min(device_loads.keys(), key=lambda d: device_loads[d])
            available_slots = self.max_tasks_per_device - device_loads[target_device]
            
            if available_slots <= 0:
                self.logger.warning("All devices at capacity, some tasks may be dropped")
                break
            
            # 할당 가능한 만큼 태스크 할당
            tasks_to_assign = remaining_tasks[:available_slots]
            remaining_tasks = remaining_tasks[available_slots:]
            
            device_assignments[target_device].extend(tasks_to_assign)
            device_loads[target_device] += len(tasks_to_assign)
            
            self.logger.debug(f"Split assigned {len(tasks_to_assign)} tasks to {target_device}")
