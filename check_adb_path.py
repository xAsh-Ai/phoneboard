"""
ADB Path Diagnostic Script
Checks where ADB is actually installed
"""

from pathlib import Path
import subprocess
import sys

print("=" * 60)
print("ADB Path Diagnostic")
print("=" * 60)

# Check 1: Laixi path
laixi_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
print(f"\n1. Checking Laixi path: {laixi_path}")
if Path(laixi_path).exists():
    print("   ✓ FOUND at Laixi path")
    print(f"   File size: {Path(laixi_path).stat().st_size} bytes")
else:
    print("   ✗ NOT FOUND at Laixi path")

# Check 2: PATH environment variable
print("\n2. Checking PATH with 'where' command:")
try:
    result = subprocess.run(['where', 'adb'], capture_output=True, text=True, timeout=5)
    if result.returncode == 0:
        paths = result.stdout.strip().split('\n')
        print(f"   ✓ FOUND {len(paths)} location(s):")
        for p in paths:
            print(f"      - {p}")
    else:
        print("   ✗ NOT FOUND in PATH")
        if result.stderr:
            print(f"   Error: {result.stderr}")
except Exception as e:
    print(f"   ✗ Error running 'where': {e}")

# Check 3: Common Android SDK paths
print("\n3. Checking common Android SDK locations:")
common_paths = [
    Path.home() / "AppData/Local/Android/Sdk/platform-tools/adb.exe",
    Path("C:/Android/sdk/platform-tools/adb.exe"),
    Path("C:/Program Files/Android/android-sdk/platform-tools/adb.exe"),
]

for p in common_paths:
    if p.exists():
        print(f"   ✓ FOUND at {p}")
    else:
        print(f"   ✗ NOT at {p}")

# Check 4: Try running adb directly
print("\n4. Testing ADB execution:")
try:
    result = subprocess.run(['adb', 'version'], capture_output=True, text=True, timeout=5)
    if result.returncode == 0:
        version = result.stdout.strip().split('\n')[0]
        print(f"   ✓ ADB executable: {version}")
    else:
        print("   ✗ ADB command failed")
except FileNotFoundError:
    print("   ✗ 'adb' not found in PATH")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n" + "=" * 60)
print("Diagnostic Complete")
print("=" * 60)