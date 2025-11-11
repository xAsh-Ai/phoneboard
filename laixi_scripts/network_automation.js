
"auto";

console.show();
console.log("🌐 PhoneBoard 네트워크 자동 연결 시작...");

// WiFi 설정 열기
function openWiFiSettings() {
    console.log("📱 WiFi 설정 열기...");
    app.startActivity({
        action: "android.settings.WIFI_SETTINGS"
    });
    sleep(2000);
}

// WiFi 자동 연결
function connectToWiFi(ssid, password) {
    console.log("🔗 WiFi 연결 시도: " + ssid);
    
    // WiFi 목록에서 SSID 찾기
    var wifiList = textContains(ssid);
    if (wifiList.exists()) {
        wifiList.click();
        sleep(1000);
        
        // 비밀번호 입력 (필요한 경우)
        if (password && password.length > 0) {
            var passwordField = className("EditText");
            if (passwordField.exists()) {
                passwordField.setText(password);
                sleep(500);
                
                // 연결 버튼 클릭
                var connectBtn = textContains("연결").or(textContains("Connect"));
                if (connectBtn.exists()) {
                    connectBtn.click();
                    sleep(3000);
                }
            }
        }
        
        console.log("✅ WiFi 연결 완료: " + ssid);
        return true;
    }
    
    console.log("❌ WiFi 네트워크를 찾을 수 없음: " + ssid);
    return false;
}

// 모바일 데이터 활성화
function enableMobileData() {
    console.log("📶 모바일 데이터 활성화...");
    
    // 설정 앱 열기
    app.startActivity({
        action: "android.settings.SETTINGS"
    });
    sleep(2000);
    
    // 네트워크 및 인터넷 또는 연결 설정 찾기
    var networkSettings = textContains("네트워크").or(textContains("연결")).or(textContains("Network"));
    if (networkSettings.exists()) {
        networkSettings.click();
        sleep(1500);
        
        // 모바일 데이터 설정 찾기
        var mobileData = textContains("모바일 데이터").or(textContains("Mobile data"));
        if (mobileData.exists()) {
            mobileData.click();
            sleep(1000);
            
            // 모바일 데이터 스위치 활성화
            var dataSwitch = className("Switch").or(className("android.widget.Switch"));
            if (dataSwitch.exists() && !dataSwitch.checked()) {
                dataSwitch.click();
                sleep(1000);
                console.log("✅ 모바일 데이터 활성화 완료");
                return true;
            }
        }
    }
    
    console.log("❌ 모바일 데이터 활성화 실패");
    return false;
}

// 네트워크 연결 확인
function checkNetworkConnection() {
    console.log("🔍 네트워크 연결 상태 확인...");
    
    // 브라우저로 연결 테스트
    app.startActivity({
        action: "android.intent.action.VIEW",
        data: "https://www.google.com"
    });
    sleep(3000);
    
    // 페이지 로딩 확인
    var googleLogo = textContains("Google").or(idContains("logo"));
    if (googleLogo.exists()) {
        console.log("✅ 인터넷 연결 확인됨");
        back();
        return true;
    }
    
    console.log("❌ 인터넷 연결 실패");
    back();
    return false;
}

// 메인 실행 함수
function main() {
    console.log("🚀 PhoneBoard 네트워크 자동 설정 시작");
    
    // 1. WiFi 연결 시도
    openWiFiSettings();
    var wifiConnected = connectToWiFi("PhoneBoard_WiFi", "phoneboard2024");
    
    if (!wifiConnected) {
        console.log("📶 WiFi 연결 실패 - 모바일 데이터로 전환");
        enableMobileData();
    }
    
    // 2. 네트워크 연결 확인
    sleep(2000);
    var networkOk = checkNetworkConnection();
    
    if (networkOk) {
        console.log("🎉 네트워크 설정 완료!");
        // 성공 신호 파일 생성
        files.write("/sdcard/phoneboard_network_ok.txt", "SUCCESS");
    } else {
        console.log("❌ 네트워크 설정 실패");
        files.write("/sdcard/phoneboard_network_fail.txt", "FAIL");
    }
    
    console.hide();
}

// 실행
main();
