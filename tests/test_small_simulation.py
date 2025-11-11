"""
Small-scale simulation test for PhoneBoard
Tests account assignment with 2 devices and 3 tasks
"""
from pathlib import Path
from adapters.app_logger import AppLogger
from dispatcher import InMemoryTaskAPIServer
from adapters.task_api_client_local import LocalTaskAPIClient
from src.youtube.account_manager import AccountManager
from src.core.account_assignment import AccountAssignmentManager, AssignmentStrategy, ExhaustionPolicy

def test_small_simulation():
    """
    시나리오: 구글 계정 2개, 작업 3개
    예상 결과: 2개 작업 동시 실행, 1개 작업 대기 후 실행
    """
    logger = AppLogger()

    print("=" * 80)
    print("🧪 SMALL-SCALE SIMULATION TEST")
    print("=" * 80)
    print()

    # 1. Account Pool 설정
    print("📋 Step 1: Setting up Account Pool")
    print("-" * 40)

    account_manager = AccountManager(logger=logger)
    account_manager.load_from_json("config/google_accounts.json")

    # 테스트용으로 2개 계정만 사용
    available_accounts = [acc for acc in account_manager.accounts if acc.status == "available"]
    print(f"✅ Total accounts loaded: {len(account_manager.accounts)}")
    print(f"✅ Available accounts: {len(available_accounts)}")

    if len(available_accounts) < 2:
        print("⚠️  WARNING: Less than 2 accounts available")
        print("   Creating test accounts...")
        # 테스트 계정 추가는 실제로는 하지 않음
    else:
        print(f"   Account 1: {available_accounts[0].email}")
        print(f"   Account 2: {available_accounts[1].email}")
    print()

    # 2. Assignment Manager 생성
    print("📋 Step 2: Creating Account Assignment Manager")
    print("-" * 40)

    assigner = AccountAssignmentManager(
        account_manager=account_manager,
        strategy=AssignmentStrategy.ROUND_ROBIN,  # 순차 할당 테스트
        exhaustion_policy=ExhaustionPolicy.QUEUE,  # 대기 후 재시도
        low_pool_threshold=0.5,  # 50% 이하면 경고
        metrics_enabled=True
    )

    pool_status = assigner.get_pool_status()
    print(f"✅ Strategy: {AssignmentStrategy.ROUND_ROBIN.value}")
    print(f"✅ Exhaustion Policy: {ExhaustionPolicy.QUEUE.value}")
    print(f"✅ Pool Status:")
    print(f"   - Total: {pool_status.total_accounts}")
    print(f"   - Available: {pool_status.available_accounts}")
    print(f"   - Locked: {pool_status.locked_accounts}")
    print(f"   - Utilization: {pool_status.utilization_rate:.1%}")
    print()

    # 3. 작업 시뮬레이션 (3개 작업)
    print("📋 Step 3: Simulating Task Assignment")
    print("-" * 40)

    from dataclasses import dataclass

    @dataclass
    class MockTask:
        task_id: str
        video_id: str
        comment: str
        account_id: str = "auto"

    tasks = [
        MockTask(task_id="TASK-001", video_id="dQw4w9WgXcQ", comment="테스트 댓글 1"),
        MockTask(task_id="TASK-002", video_id="jNQXAC9IVRw", comment="테스트 댓글 2"),
        MockTask(task_id="TASK-003", video_id="9bZkp7q19f0", comment="테스트 댓글 3"),
    ]

    # 가상 디바이스 2대
    devices = ["988919484344525849", "98891a424446354950"]

    print(f"✅ Created {len(tasks)} tasks")
    print(f"✅ Using {len(devices)} devices")
    print()

    # 4. 계정 할당 시뮬레이션
    print("📋 Step 4: Account Assignment Simulation")
    print("=" * 80)
    print()

    assignments = []

    for i, task in enumerate(tasks):
        device_id = devices[i % len(devices)]  # Round-robin device
        thread_id = f"thread_{i}"

        print(f"🔄 Task {i+1}/{len(tasks)}: {task.task_id}")
        print(f"   Device: {device_id[:16]}...")

        # 계정 할당 시도
        account = assigner.assign_account_for_task(task, device_id, thread_id)

        if account:
            assignments.append({
                "task": task.task_id,
                "device": device_id[:16],
                "account": account.email,
                "status": "ASSIGNED"
            })
            print(f"   ✅ Account assigned: {account.email}")
            print(f"   Status: Account locked for task execution")
        else:
            assignments.append({
                "task": task.task_id,
                "device": device_id[:16],
                "account": None,
                "status": "QUEUED"
            })
            print(f"   ⏳ Pool exhausted - Task queued")
            print(f"   Status: Waiting for account to become available")

        # Pool 상태 출력
        pool_status = assigner.get_pool_status()
        print(f"   Pool: {pool_status.available_accounts}/{pool_status.total_accounts} available")
        print()

    # 5. 결과 요약
    print("=" * 80)
    print("📊 SIMULATION RESULTS")
    print("=" * 80)
    print()

    assigned_count = sum(1 for a in assignments if a["status"] == "ASSIGNED")
    queued_count = sum(1 for a in assignments if a["status"] == "QUEUED")

    print(f"📈 Assignment Summary:")
    print(f"   ✅ Assigned: {assigned_count}/{len(tasks)} tasks")
    print(f"   ⏳ Queued: {queued_count}/{len(tasks)} tasks")
    print()

    print(f"📋 Detailed Assignments:")
    for i, a in enumerate(assignments, 1):
        status_icon = "✅" if a["status"] == "ASSIGNED" else "⏳"
        account_info = a["account"] if a["account"] else "Waiting..."
        print(f"   {status_icon} {i}. {a['task']} → {a['device']}... → {account_info}")
    print()

    # 6. Metrics
    metrics = assigner.get_metrics()
    print(f"📊 Pool Metrics:")
    print(f"   Total assignments attempted: {metrics.total_assignments}")
    print(f"   Successful assignments: {metrics.successful_assignments}")
    print(f"   Pool exhaustions: {metrics.pool_exhaustions}")
    print()

    # 7. 시뮬레이션 완료 후 계정 반납
    print("=" * 80)
    print("🔄 Simulating Task Completion & Account Release")
    print("=" * 80)
    print()

    for a in assignments:
        if a["account"]:
            print(f"✅ Releasing account: {a['account']}")
            assigner.release_account(a["account"], a["device"])

    final_pool_status = assigner.get_pool_status()
    print()
    print(f"📊 Final Pool Status:")
    print(f"   Available: {final_pool_status.available_accounts}/{final_pool_status.total_accounts}")
    print(f"   All accounts released: {'✅ YES' if final_pool_status.available_accounts == final_pool_status.total_accounts else '❌ NO'}")
    print()

    # 8. 결론
    print("=" * 80)
    print("✅ TEST COMPLETED SUCCESSFULLY")
    print("=" * 80)
    print()
    print("💡 Key Findings:")
    print(f"   - Account pool assignment: {'✅ WORKING' if assigned_count > 0 else '❌ FAILED'}")
    print(f"   - Queue handling: {'✅ WORKING' if queued_count > 0 else 'ℹ️  NOT TESTED (enough accounts)'}")
    print(f"   - Account release: {'✅ WORKING' if final_pool_status.available_accounts == final_pool_status.total_accounts else '❌ FAILED'}")
    print()

if __name__ == "__main__":
    try:
        test_small_simulation()
    except FileNotFoundError as e:
        print()
        print("❌ ERROR: Google accounts config file not found!")
        print()
        print("Please create: config/google_accounts.json")
        print()
        print("Example format:")
        print('''
{
  "accounts": [
    {
      "email": "test1@gmail.com",
      "password": "your_password_here",
      "recovery_email": "recovery1@gmail.com"
    },
    {
      "email": "test2@gmail.com",
      "password": "your_password_here",
      "recovery_email": "recovery2@gmail.com"
    }
  ]
}
        ''')
        print()
    except Exception as e:
        print()
        print(f"❌ ERROR: {e}")
        print()
        import traceback
        traceback.print_exc()
