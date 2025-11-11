"""
Diagnostic script to debug ip.txt path resolution
"""
import sys
from pathlib import Path

# Simulate GUI's path setup
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / 'src'))

print("=" * 80)
print("PATH RESOLUTION DIAGNOSTIC")
print("=" * 80)
print(f"Project root: {project_root}")
print(f"Current working dir: {Path.cwd()}")
print(f"sys.path entries:")
for i, p in enumerate(sys.path[:5]):
    print(f"  [{i}] {p}")
print()

# Import and check
try:
    from nekobox.proxy_pool_manager import ProxyPoolManager
    import nekobox.proxy_pool_manager
    
    manager_file = Path(nekobox.proxy_pool_manager.__file__)
    calculated_path = manager_file.parent.parent.parent / 'ip.txt'
    
    print("[IMPORT SUCCESS]")
    print(f"Manager module file: {manager_file}")
    print(f"Manager file absolute: {manager_file.absolute()}")
    print()
    
    print("[PATH CALCULATION]")
    print(f"manager_file.parent (nekobox/): {manager_file.parent}")
    print(f"manager_file.parent.parent (src/): {manager_file.parent.parent}")
    print(f"manager_file.parent.parent.parent (project): {manager_file.parent.parent.parent}")
    print(f"Calculated ip.txt path: {calculated_path}")
    print(f"Calculated path absolute: {calculated_path.absolute()}")
    print(f"Path exists: {calculated_path.exists()}")
    print()
    
    print("[EXPECTED PATH]")
    expected_path = project_root / 'ip.txt'
    print(f"Expected ip.txt path: {expected_path}")
    print(f"Expected path exists: {expected_path.exists()}")
    print()
    
    print("[COMPARISON]")
    print(f"Paths match: {calculated_path.absolute() == expected_path.absolute()}")
    
    if calculated_path.absolute() != expected_path.absolute():
        print(f"[ERROR] Path mismatch!")
        print(f"  Calculated: {calculated_path.absolute()}")
        print(f"  Expected:   {expected_path.absolute()}")
    
    # Try to instantiate
    print()
    print("[TESTING INSTANTIATION]")
    manager = ProxyPoolManager()
    print(f"ProxyPoolManager initialized")
    print(f"Manager ip_file: {manager.ip_file}")
    print(f"Manager ip_file exists: {manager.ip_file.exists()}")
    print(f"Proxy pool size: {len(manager.proxy_pool)}")
    
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

print("=" * 80)
