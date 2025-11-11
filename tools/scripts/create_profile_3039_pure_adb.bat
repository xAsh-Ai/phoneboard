@echo off
echo Creating NekoBox profile on device 3039 using pure ADB...
echo.

set ADB="C:\Program Files\Laixi\tools\platform-tools\adb.exe"
set DEVICE=988b19394652323039

echo 1. Launching NekoBox...
%ADB% -s %DEVICE% shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity
timeout /t 3 /nobreak >nul

echo 2. Clicking + button...
%ADB% -s %DEVICE% shell input tap 972 138
timeout /t 2 /nobreak >nul

echo 3. Clicking arrow to proceed...
%ADB% -s %DEVICE% shell input tap 735 162
timeout /t 2 /nobreak >nul

echo 4. Selecting SOCKS option...
%ADB% -s %DEVICE% shell input tap 540 882
timeout /t 2 /nobreak >nul

echo 5. Setting Server to 211.254.24.43...
%ADB% -s %DEVICE% shell input tap 540 1135
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input text 211.254.24.43
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input tap 856 1002
timeout /t 1 /nobreak >nul

echo 6. Setting Port to 4020...
%ADB% -s %DEVICE% shell input tap 540 1403
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input text 4020
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input tap 856 1002
timeout /t 1 /nobreak >nul

echo 7. Setting Username to nicegolf...
%ADB% -s %DEVICE% shell input tap 540 1645
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input text nicegolf
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input tap 856 1002
timeout /t 1 /nobreak >nul

echo 8. Scrolling to password field...
%ADB% -s %DEVICE% shell input swipe 540 1600 540 800 300
timeout /t 1 /nobreak >nul

echo 9. Setting Password to 1234...
%ADB% -s %DEVICE% shell input tap 540 1000
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input text 1234
timeout /t 1 /nobreak >nul
%ADB% -s %DEVICE% shell input tap 856 1002
timeout /t 1 /nobreak >nul

echo 10. Scrolling back...
%ADB% -s %DEVICE% shell input swipe 540 800 540 1600 300
timeout /t 1 /nobreak >nul

echo 11. Saving profile...
%ADB% -s %DEVICE% shell input tap 650 138
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo Profile creation completed!
echo ========================================
echo Server: 211.254.24.43
echo Port: 4020
echo Username: nicegolf
echo Password: 1234
echo ========================================

pause
