# CODEX Type Safety 미션: Import 에러 예방 시스템

## 🎯 미션 목표

**절대 원하지 않는 결과**: `NameError: name 'Any' is not defined`와 같은 타입 힌트 import 에러 발생

**달성 목표**: 모든 Python 파일에서 타입 힌트 사용 시 필요한 import가 누락되지 않도록 자동 검증 및 수정

---

## 📋 STEP 1: 문제 상황 파악

### 1.1 발생한 에러 분석

**에러 메시지**:
```
프로그램 시작에 오류
오류: name 'Any' is not defined

해결 방법:
1. Python 3.8 이상의 올바른 것이 확인 필요
2. 터미널에서 'pip install -r requirements.txt' 실행
3. 또다가 계속되면 run_phoneboard.bat으로 실행해보세요
```

**실제 원인**:
```python
# src/nekobox/nekobox_vpn_controller.py
from typing import List, Dict, Optional, Tuple  # ❌ Any가 없음!

def get_profile_list(self, device_id: str) -> List[Dict[str, Any]]:  # ❌ Any 사용
    """..."""
```

**영향 범위**: 프로그램 전체가 실행되지 않음 (GUI 시작 실패)

### 1.2 타입 힌트 Import 패턴 조사

**조사 항목**:
1. 프로젝트의 모든 `.py` 파일 스캔
2. `from typing import ...` 구문 추출
3. 타입 힌트 사용 패턴 분석 (함수 시그니처, 변수 타입 등)
4. Import와 실제 사용 불일치 찾기

**필요한 정보**:
```python
# 파일별로 조사:
{
    "파일 경로": {
        "imported_types": ["List", "Dict", "Optional"],  # 현재 import된 타입
        "used_types": ["List", "Dict", "Optional", "Any", "Tuple"],  # 실제 사용된 타입
        "missing_types": ["Any", "Tuple"],  # 누락된 타입
        "unused_types": []  # 사용되지 않는 import
    }
}
```

**조사 방법**:
```bash
# 1. typing import 사용하는 모든 파일 찾기
grep -r "from typing import" src/ gui/ --include="*.py"

# 2. 각 파일에서 타입 힌트 사용 패턴 추출
# - 함수 반환 타입: -> Type
# - 함수 파라미터: param: Type
# - 변수 타입: var: Type = ...
```

---

## 📋 STEP 2: 해결 방안 설계

### 2.1 즉시 수정 (Quick Fix)

**목표**: 현재 발생한 모든 import 에러 즉시 수정

**실행 계획**:

```python
# Phase 1: 전체 파일 스캔 스크립트 작성
# tools/check_type_imports.py

import ast
import re
from pathlib import Path
from typing import Dict, Set, List, Tuple

TYPING_TYPES = {
    # 기본 컨테이너
    'List', 'Dict', 'Set', 'Tuple', 'FrozenSet',
    # Optional/Union
    'Optional', 'Union',
    # 제네릭
    'Any', 'TypeVar', 'Generic',
    # Callable
    'Callable',
    # 기타
    'Literal', 'Final', 'ClassVar', 'Protocol',
    # 타입 체크용
    'TYPE_CHECKING',
}

def scan_file(filepath: Path) -> Dict[str, Set[str]]:
    """
    파일을 스캔하여 import된 타입과 사용된 타입 추출

    Returns:
        {
            'imported': {'List', 'Dict'},
            'used': {'List', 'Dict', 'Any', 'Tuple'},
            'missing': {'Any', 'Tuple'},
            'unused': set()
        }
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # AST 파싱으로 정확한 분석
    try:
        tree = ast.parse(content)
    except:
        return None

    # Import된 타입 추출
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module == 'typing':
                for alias in node.names:
                    imported.add(alias.name)

    # 사용된 타입 추출 (정규식 + AST)
    used = set()

    # 1. 함수 시그니처에서 추출
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            # 반환 타입
            if node.returns:
                used.update(extract_types_from_annotation(node.returns))
            # 파라미터 타입
            for arg in node.args.args:
                if arg.annotation:
                    used.update(extract_types_from_annotation(arg.annotation))

    # 2. 변수 타입 힌트에서 추출
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign):
            if node.annotation:
                used.update(extract_types_from_annotation(node.annotation))

    # typing 모듈의 타입만 필터링
    used = used & TYPING_TYPES
    imported = imported & TYPING_TYPES

    return {
        'imported': imported,
        'used': used,
        'missing': used - imported,
        'unused': imported - used
    }

def extract_types_from_annotation(node) -> Set[str]:
    """AST 노드에서 타입 이름 추출"""
    types = set()

    if isinstance(node, ast.Name):
        types.add(node.id)
    elif isinstance(node, ast.Subscript):
        # List[str], Dict[str, Any] 등
        if isinstance(node.value, ast.Name):
            types.add(node.value.id)
        # 재귀적으로 내부 타입도 추출
        if isinstance(node.slice, ast.Tuple):
            for elt in node.slice.elts:
                types.update(extract_types_from_annotation(elt))
        else:
            types.update(extract_types_from_annotation(node.slice))

    return types

def fix_imports(filepath: Path, missing: Set[str]) -> bool:
    """
    파일의 typing import에 누락된 타입 추가

    Returns:
        True if fixed, False if error
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # typing import 라인 찾기
    import_line_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith('from typing import'):
            import_line_idx = i
            break

    if import_line_idx is None:
        # typing import가 없으면 추가
        # 다른 import 다음에 추가
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.strip().startswith('import ') or line.strip().startswith('from '):
                insert_idx = i + 1

        new_import = f"from typing import {', '.join(sorted(missing))}\n"
        lines.insert(insert_idx, new_import)
    else:
        # 기존 import에 추가
        import_line = lines[import_line_idx]

        # 기존 import 파싱
        match = re.search(r'from typing import (.+)', import_line)
        if match:
            existing = match.group(1).strip()
            # 여러 줄로 나뉘어진 경우 처리
            if '(' in existing:
                # from typing import (
                #     List, Dict,
                #     Optional
                # )
                end_idx = import_line_idx
                for j in range(import_line_idx, len(lines)):
                    if ')' in lines[j]:
                        end_idx = j
                        break

                # 마지막 줄 찾아서 추가
                last_line = lines[end_idx]
                indent = len(last_line) - len(last_line.lstrip())
                new_types = ',\n'.join([' ' * indent + t for t in sorted(missing)])
                lines[end_idx] = last_line.replace(')', f',\n{new_types}\n)')
            else:
                # 한 줄 import
                existing_types = [t.strip() for t in existing.split(',')]
                all_types = sorted(set(existing_types) | missing)
                lines[import_line_idx] = f"from typing import {', '.join(all_types)}\n"

    # 파일 저장
    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    return True

def main():
    """전체 프로젝트 스캔 및 자동 수정"""
    project_root = Path(__file__).parent.parent

    results = {}
    errors = []

    # src/, gui/ 디렉토리 스캔
    for directory in ['src', 'gui']:
        dir_path = project_root / directory
        if not dir_path.exists():
            continue

        for py_file in dir_path.rglob('*.py'):
            if '__pycache__' in str(py_file):
                continue

            result = scan_file(py_file)
            if result and result['missing']:
                results[str(py_file)] = result
                errors.append({
                    'file': str(py_file.relative_to(project_root)),
                    'missing': result['missing']
                })

    # 리포트 출력
    print("=" * 80)
    print("타입 힌트 Import 검증 리포트")
    print("=" * 80)
    print()

    if not errors:
        print("✅ 모든 파일의 타입 import가 정상입니다!")
        return

    print(f"❌ {len(errors)}개 파일에서 누락된 import 발견:")
    print()

    for error in errors:
        print(f"파일: {error['file']}")
        print(f"  누락된 타입: {', '.join(sorted(error['missing']))}")
        print()

    # 자동 수정 여부 확인
    response = input("\n자동으로 수정하시겠습니까? (y/N): ").strip().lower()

    if response == 'y':
        print("\n수정 중...")
        for filepath, result in results.items():
            if result['missing']:
                try:
                    fix_imports(Path(filepath), result['missing'])
                    print(f"✅ {Path(filepath).relative_to(project_root)}")
                except Exception as e:
                    print(f"❌ {Path(filepath).relative_to(project_root)}: {e}")

        print("\n✅ 모든 파일 수정 완료!")
        print("\n다음 명령으로 변경사항 확인:")
        print("  git diff")
    else:
        print("\n수정 취소됨")

if __name__ == '__main__':
    main()
```

**실행**:
```bash
# 스크립트 생성
# tools/check_type_imports.py 파일 생성

# 실행
python tools/check_type_imports.py

# 출력 예시:
# ================================================================================
# 타입 힌트 Import 검증 리포트
# ================================================================================
#
# ❌ 3개 파일에서 누락된 import 발견:
#
# 파일: src/nekobox/nekobox_vpn_controller.py
#   누락된 타입: Any
#
# 파일: src/nekobox/hybrid_nekobox_profile_creator.py
#   누락된 타입: Tuple
#
# 파일: gui/controllers.py
#   누락된 타입: Any
#
# 자동으로 수정하시겠습니까? (y/N): y
```

### 2.2 예방 시스템 구축 (Pre-commit Hook)

**목표**: 코드 커밋 전에 자동으로 타입 import 검증

**실행 계획**:

```bash
# .git/hooks/pre-commit 파일 생성

#!/usr/bin/env python3
"""
Pre-commit hook: 타입 힌트 import 검증

커밋하려는 Python 파일들의 typing import를 자동 검증
"""

import sys
import subprocess
from pathlib import Path

def main():
    # Git staged 파일 중 Python 파일만 추출
    result = subprocess.run(
        ['git', 'diff', '--cached', '--name-only', '--diff-filter=ACM'],
        capture_output=True,
        text=True
    )

    py_files = [
        f for f in result.stdout.strip().split('\n')
        if f.endswith('.py') and Path(f).exists()
    ]

    if not py_files:
        sys.exit(0)  # Python 파일이 없으면 통과

    # check_type_imports.py 실행
    result = subprocess.run(
        ['python', 'tools/check_type_imports.py', '--check-only'] + py_files,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print("❌ 타입 힌트 import 검증 실패!")
        print(result.stdout)
        print("\n다음 명령으로 자동 수정:")
        print("  python tools/check_type_imports.py")
        print("\n또는 다음 명령으로 검증 우회 (권장하지 않음):")
        print("  git commit --no-verify")
        sys.exit(1)

    print("✅ 타입 힌트 import 검증 통과")
    sys.exit(0)

if __name__ == '__main__':
    main()
```

**설치**:
```bash
# Pre-commit hook 활성화
chmod +x .git/hooks/pre-commit

# 또는 pre-commit 프레임워크 사용
pip install pre-commit

# .pre-commit-config.yaml 생성
cat > .pre-commit-config.yaml << 'EOF'
repos:
  - repo: local
    hooks:
      - id: check-type-imports
        name: Check typing imports
        entry: python tools/check_type_imports.py --check-only
        language: system
        types: [python]
        pass_filenames: true
EOF

# 설치
pre-commit install
```

### 2.3 VS Code 통합 (실시간 검증)

**목표**: 코드 작성 중 실시간으로 누락된 import 경고

**실행 계획**:

```json
// .vscode/settings.json
{
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.linting.pylintArgs": [
        "--load-plugins=pylint_typing_checker"
    ],

    // Mypy 타입 체커 활성화
    "python.linting.mypyEnabled": true,
    "python.linting.mypyArgs": [
        "--strict",
        "--ignore-missing-imports"
    ],

    // 저장 시 자동 import 정리
    "editor.codeActionsOnSave": {
        "source.organizeImports": true
    }
}
```

**Mypy 설정**:
```ini
# mypy.ini
[mypy]
python_version = 3.8
warn_return_any = True
warn_unused_configs = True
disallow_untyped_defs = False
check_untyped_defs = True

# 외부 라이브러리는 무시
[mypy-adb.*]
ignore_missing_imports = True

[mypy-lxml.*]
ignore_missing_imports = True
```

---

## 📋 STEP 3: 실행 체크리스트

### Phase 1: 즉시 수정 (1시간)

- [ ] **Task 1.1**: `tools/check_type_imports.py` 스크립트 작성
  - [ ] AST 기반 파싱 구현
  - [ ] Import 추출 로직
  - [ ] 타입 사용 분석 로직
  - [ ] 자동 수정 로직

- [ ] **Task 1.2**: 전체 프로젝트 스캔 실행
  ```bash
  python tools/check_type_imports.py
  ```
  - [ ] 모든 누락된 import 발견
  - [ ] 리포트 검토

- [ ] **Task 1.3**: 자동 수정 실행
  - [ ] 스크립트로 일괄 수정
  - [ ] `git diff`로 변경사항 확인
  - [ ] 수동 검토 (혹시 모를 오수정)

- [ ] **Task 1.4**: 프로그램 실행 테스트
  ```bash
  python phoneboard.pyw
  ```
  - [ ] 에러 없이 실행되는지 확인
  - [ ] 모든 기능 정상 작동 확인

### Phase 2: Pre-commit Hook 설치 (30분)

- [ ] **Task 2.1**: Pre-commit hook 스크립트 작성
  - [ ] `.git/hooks/pre-commit` 파일 생성
  - [ ] 실행 권한 부여 (`chmod +x`)

- [ ] **Task 2.2**: Pre-commit 프레임워크 설치 (선택)
  ```bash
  pip install pre-commit
  pre-commit install
  ```
  - [ ] `.pre-commit-config.yaml` 작성
  - [ ] 테스트 실행

- [ ] **Task 2.3**: Hook 테스트
  ```bash
  # 일부러 에러 만들기
  # src/test.py에서 Any 사용하되 import 안하기
  git add src/test.py
  git commit -m "test"
  # ❌ 커밋 실패해야 함

  # 수정 후
  python tools/check_type_imports.py
  git add src/test.py
  git commit -m "test"
  # ✅ 커밋 성공해야 함
  ```

### Phase 3: VS Code 통합 (30분)

- [ ] **Task 3.1**: Mypy 설치
  ```bash
  pip install mypy
  ```

- [ ] **Task 3.2**: VS Code 설정 파일 업데이트
  - [ ] `.vscode/settings.json` 수정
  - [ ] `mypy.ini` 생성

- [ ] **Task 3.3**: VS Code 재시작 및 테스트
  - [ ] Python 파일 열어서 타입 에러 확인
  - [ ] 실시간 경고 작동 확인

### Phase 4: CI/CD 통합 (선택, 1시간)

- [ ] **Task 4.1**: GitHub Actions workflow 생성
  ```yaml
  # .github/workflows/type-check.yml
  name: Type Check

  on: [push, pull_request]

  jobs:
    type-check:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v2
        - uses: actions/setup-python@v2
          with:
            python-version: 3.8
        - name: Install dependencies
          run: pip install -r requirements.txt
        - name: Check typing imports
          run: python tools/check_type_imports.py --check-only
        - name: Run mypy
          run: mypy src/ gui/
  ```

### Phase 5: 문서화 (30분)

- [ ] **Task 5.1**: 개발자 가이드 업데이트
  - [ ] `CONTRIBUTING.md`에 타입 힌트 규칙 추가
  - [ ] Import 검증 방법 설명

- [ ] **Task 5.2**: README 업데이트
  - [ ] Pre-commit hook 설치 방법
  - [ ] 개발 환경 설정 가이드

---

## 📊 검증 기준

### 성공 기준

1. **즉시 수정 완료**:
   - [ ] `python tools/check_type_imports.py` 실행 시 에러 0개
   - [ ] `python phoneboard.pyw` 정상 실행
   - [ ] 모든 GUI 기능 정상 작동

2. **예방 시스템 작동**:
   - [ ] Pre-commit hook에서 타입 에러 감지
   - [ ] VS Code에서 실시간 경고 표시
   - [ ] Git commit 전에 자동 검증

3. **개발자 경험**:
   - [ ] 에러 메시지가 명확하고 해결 방법 제시
   - [ ] 자동 수정 기능으로 1분 내 해결 가능
   - [ ] 개발 흐름 방해 최소화

### 테스트 시나리오

**시나리오 1: 새 파일 작성**
```python
# src/test_new_feature.py
from typing import List, Dict  # ❌ Any 누락

def process_data(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {}
```

**기대 결과**:
- VS Code에서 즉시 빨간 줄 표시
- Pre-commit hook에서 커밋 차단
- `python tools/check_type_imports.py` 실행 시 자동 수정

**시나리오 2: 기존 파일 수정**
```python
# src/existing_file.py
from typing import List, Optional

# 새로 추가
def get_items() -> Dict[str, Any]:  # ❌ Dict, Any 누락
    return {}
```

**기대 결과**:
- 저장 시 VS Code가 경고
- Git add 시 pre-commit hook 실패
- 자동 수정 제안

---

## 🚀 최종 산출물

### 1. 도구 스크립트
- `tools/check_type_imports.py` - 타입 import 검증 및 자동 수정

### 2. Hook 스크립트
- `.git/hooks/pre-commit` - Git 커밋 전 검증

### 3. 설정 파일
- `.vscode/settings.json` - VS Code 타입 체커 활성화
- `mypy.ini` - Mypy 설정
- `.pre-commit-config.yaml` - Pre-commit 프레임워크 설정

### 4. CI/CD (선택)
- `.github/workflows/type-check.yml` - GitHub Actions

### 5. 문서
- `CONTRIBUTING.md` - 개발자 가이드 업데이트
- `docs/TYPE_SAFETY_GUIDE.md` - 타입 안전성 가이드

---

## 💡 추가 개선 아이디어

### Level 1: 기본 검증
- [x] Import 누락 검증
- [ ] 사용하지 않는 import 정리

### Level 2: 고급 검증
- [ ] 타입 일관성 검증 (Optional[str] vs str | None)
- [ ] 제네릭 타입 완전성 검증 (Dict vs Dict[str, Any])
- [ ] 순환 import 검증

### Level 3: 자동 수정
- [ ] 타입 추론으로 자동 타입 힌트 추가
- [ ] Pydantic 모델 자동 생성
- [ ] 타입 stub 파일(.pyi) 자동 생성

---

## 📞 문제 발생 시

### Q: 스크립트 실행 시 에러 발생
**A**: Python 버전 및 의존성 확인
```bash
python --version  # 3.8 이상 필요
pip install -r requirements.txt
```

### Q: Pre-commit hook이 작동하지 않음
**A**: 실행 권한 및 경로 확인
```bash
ls -la .git/hooks/pre-commit  # 실행 권한 확인
chmod +x .git/hooks/pre-commit
```

### Q: VS Code에서 mypy 경고가 안 보임
**A**: Python extension 재시작
```
Ctrl+Shift+P → "Python: Restart Language Server"
```

### Q: 자동 수정이 잘못된 결과 생성
**A**: Git으로 되돌리고 수동 수정
```bash
git checkout -- <파일명>
# 수동으로 import 수정
```

---

**작성일**: 2025-10-29
**목표 완료 시간**: 3시간
**우선순위**: 🔥 긴급 (P0)
