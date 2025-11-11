
"auto";

console.show();
console.log("📺 YouTube APK 자동 설치 시작...");

// APK 다운로드 함수
function downloadYouTubeAPK() {
    console.log("📥 YouTube APK 다운로드 중...");
    
    // 브라우저로 APK 다운로드 사이트 접속
    app.startActivity({
        action: "android.intent.action.VIEW",
        data: "https://www.apkpure.com/youtube/com.google.android.youtube"
    });
    sleep(5000);
    
    // Download 버튼 찾기 및 클릭
    var downloadBtn = textContains("Download").or(textContains("다운로드"));
    if (downloadBtn.exists()) {
        downloadBtn.click();
        sleep(2000);
        
        // APK 다운로드 버튼 클릭
        var apkBtn = textContains("APK").or(textContains("Download APK"));
        if (apkBtn.exists()) {
            apkBtn.click();
            console.log("✅ YouTube APK 다운로드 시작됨");
            
            // 다운로드 완료 대기 (최대 60초)
            for (var i = 0; i < 60; i++) {
                sleep(1000);
                // 다운로드 완료 알림 확인
                var downloadComplete = textContains("다운로드 완료").or(textContains("Download complete"));
                if (downloadComplete.exists()) {
                    console.log("✅ YouTube APK 다운로드 완료");
                    return true;
                }
            }
        }
    }
    
    console.log("❌ YouTube APK 다운로드 실패");
    return false;
}

// APK 설치 함수
function installYouTubeAPK() {
    console.log("⚙️ YouTube APK 설치 중...");
    
    // 파일 관리자 열기
    app.startActivity({
        action: "android.intent.action.VIEW",
        type: "resource/folder"
    });
    sleep(2000);
    
    // Downloads 폴더로 이동
    var downloadsFolder = textContains("Downloads").or(textContains("다운로드"));
    if (downloadsFolder.exists()) {
        downloadsFolder.click();
        sleep(1500);
        
        // YouTube APK 파일 찾기
        var youtubeAPK = textContains("youtube").or(textContains("YouTube"));
        if (youtubeAPK.exists()) {
            youtubeAPK.click();
            sleep(1000);
            
            // 설치 버튼 클릭
            var installBtn = textContains("설치").or(textContains("Install"));
            if (installBtn.exists()) {
                installBtn.click();
                sleep(2000);
                
                // 권한 허용
                var allowBtn = textContains("허용").or(textContains("Allow"));
                if (allowBtn.exists()) {
                    allowBtn.click();
                    sleep(1000);
                }
                
                // 설치 완료 대기
                for (var i = 0; i < 30; i++) {
                    sleep(1000);
                    var installComplete = textContains("설치 완료").or(textContains("App installed"));
                    if (installComplete.exists()) {
                        console.log("✅ YouTube APK 설치 완료");
                        return true;
                    }
                }
            }
        }
    }
    
    console.log("❌ YouTube APK 설치 실패");
    return false;
}

// YouTube 앱 실행 확인
function verifyYouTubeInstallation() {
    console.log("🔍 YouTube 설치 확인...");
    
    // YouTube 앱 실행
    app.launchApp("com.google.android.youtube");
    sleep(3000);
    
    // YouTube 로고 또는 홈 화면 확인
    var youtubeHome = textContains("YouTube").or(idContains("youtube"));
    if (youtubeHome.exists()) {
        console.log("✅ YouTube 앱 정상 설치 확인");
        return true;
    }
    
    console.log("❌ YouTube 앱 설치 확인 실패");
    return false;
}

// 메인 실행 함수
function main() {
    console.log("🚀 YouTube APK 자동 설치 시작");
    
    // 1. 기존 YouTube 앱 확인
    if (verifyYouTubeInstallation()) {
        console.log("✅ YouTube 앱이 이미 설치되어 있음");
        files.write("/sdcard/phoneboard_youtube_ok.txt", "ALREADY_INSTALLED");
        console.hide();
        return;
    }
    
    // 2. APK 다운로드
    var downloadSuccess = downloadYouTubeAPK();
    if (!downloadSuccess) {
        console.log("❌ APK 다운로드 실패");
        files.write("/sdcard/phoneboard_youtube_fail.txt", "DOWNLOAD_FAIL");
        console.hide();
        return;
    }
    
    // 3. APK 설치
    var installSuccess = installYouTubeAPK();
    if (!installSuccess) {
        console.log("❌ APK 설치 실패");
        files.write("/sdcard/phoneboard_youtube_fail.txt", "INSTALL_FAIL");
        console.hide();
        return;
    }
    
    // 4. 설치 확인
    if (verifyYouTubeInstallation()) {
        console.log("🎉 YouTube APK 자동 설치 완료!");
        files.write("/sdcard/phoneboard_youtube_ok.txt", "SUCCESS");
    } else {
        files.write("/sdcard/phoneboard_youtube_fail.txt", "VERIFY_FAIL");
    }
    
    console.hide();
}

// 실행
main();
