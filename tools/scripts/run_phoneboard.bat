@echo off
REM PhoneBoard GUI Launcher
REM 더블클릭으로 실행하세요

echo ====================================
echo PhoneBoard Control Panel v1.0.0
echo ====================================
echo.
echo 프로그램을 시작합니다...
echo.

REM Python 실행
python run_gui.py

REM 에러 발생 시 대기
if errorlevel 1 (
    echo.
    echo [오류] 프로그램 실행에 실패했습니다.
    echo.
    echo 가능한 원인:
    echo 1. Python이 설치되지 않았습니다
    echo 2. 필요한 패키지가 설치되지 않았습니다
    echo.
    echo 해결 방법:
    echo - Python 3.8 이상을 설치하세요
    echo - 터미널에서 'pip install -r requirements.txt' 실행
    echo.
    pause
)
