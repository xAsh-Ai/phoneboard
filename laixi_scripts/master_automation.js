
"auto";

console.show();
console.log("🎯 PhoneBoard 마스터 자동화 시작...");

// 단계별 실행 함수
function executeStep(stepName, scriptPath) {
    console.log("🔄 " + stepName + " 실행 중...");
    
    try {
        // 스크립트 파일 실행
        engines.execScriptFile(scriptPath);
        
        // 실행 완료 대기
        sleep(2000);
        
        console.log("✅ " + stepName + " 완료");
        return true;
    } catch (e) {
        console.log("❌ " + stepName + " 실패: " + e);
        return false;
    }
}

// 결과 파일 확인
function checkResultFile(filePath, timeout) {
    console.log("📋 결과 확인 중: " + filePath);
    
    for (var i = 0; i < timeout; i++) {
        if (files.exists(filePath)) {
            var result = files.read(filePath);
            console.log("📄 결과: " + result);
            return result.indexOf("SUCCESS") >= 0 || result.indexOf("ALREADY_INSTALLED") >= 0;
        }
        sleep(1000);
    }
    
    console.log("⏰ 결과 파일 대기 시간 초과");
    return false;
}

// 메인 자동화 시퀀스
function runMasterAutomation() {
    console.log("🚀 PhoneBoard 완전 자동화 시퀀스 시작");
    
    var steps = [
        {
            name: "네트워크 연결",
            script: "/sdcard/phoneboard_scripts/network_automation.js",
            resultFile: "/sdcard/phoneboard_network_ok.txt",
            timeout: 60
        },
        {
            name: "YouTube APK 설치",
            script: "/sdcard/phoneboard_scripts/youtube_apk_automation.js",
            resultFile: "/sdcard/phoneboard_youtube_ok.txt",
            timeout: 120
        },
        {
            name: "YouTube 댓글 자동화",
            script: "/sdcard/phoneboard_scripts/youtube_comment_automation.js",
            resultFile: "/sdcard/phoneboard_youtube_automation_result.json",
            timeout: 300
        }
    ];
    
    var results = [];
    
    for (var i = 0; i < steps.length; i++) {
        var step = steps[i];
        console.log("📍 [" + (i + 1) + "/" + steps.length + "] " + step.name);
        
        // 스크립트 실행
        var executeSuccess = executeStep(step.name, step.script);
        if (!executeSuccess) {
            results.push({
                step: step.name,
                status: "EXECUTE_FAIL",
                timestamp: new Date().toISOString()
            });
            continue;
        }
        
        // 결과 확인
        var resultSuccess = checkResultFile(step.resultFile, step.timeout);
        results.push({
            step: step.name,
            status: resultSuccess ? "SUCCESS" : "RESULT_FAIL",
            timestamp: new Date().toISOString()
        });
        
        if (!resultSuccess) {
            console.log("⚠️ " + step.name + " 실패 - 다음 단계로 진행");
        }
        
        // 단계 간 대기
        sleep(3000);
    }
    
    // 최종 결과 저장
    var finalResult = {
        device_id: device.getAndroidId(),
        total_steps: steps.length,
        results: results,
        timestamp: new Date().toISOString()
    };
    
    files.write("/sdcard/phoneboard_master_result.json", JSON.stringify(finalResult, null, 2));
    
    // 성공한 단계 수 계산
    var successCount = 0;
    for (var j = 0; j < results.length; j++) {
        if (results[j].status === "SUCCESS") {
            successCount++;
        }
    }
    
    console.log("🎉 PhoneBoard 자동화 완료: " + successCount + "/" + steps.length + " 단계 성공");
    
    if (successCount === steps.length) {
        console.log("✅ 모든 단계 성공 - PhoneBoard 준비 완료!");
        files.write("/sdcard/phoneboard_ready.txt", "READY");
    } else {
        console.log("⚠️ 일부 단계 실패 - 수동 확인 필요");
        files.write("/sdcard/phoneboard_partial.txt", "PARTIAL");
    }
    
    console.hide();
}

// 실행
runMasterAutomation();
