
"auto";

console.show();
console.log("💬 YouTube 댓글/답글 자동화 시작...");

// YouTube 링크 열기
function openYouTubeLink(videoUrl) {
    console.log("🔗 YouTube 링크 열기: " + videoUrl);
    
    app.startActivity({
        action: "android.intent.action.VIEW",
        data: videoUrl
    });
    sleep(5000);
    
    // YouTube 앱에서 열렸는지 확인
    var youtubePlayer = idContains("player").or(className("android.webkit.WebView"));
    if (youtubePlayer.exists()) {
        console.log("✅ YouTube 동영상 로딩 완료");
        return true;
    }
    
    console.log("❌ YouTube 동영상 로딩 실패");
    return false;
}

// 댓글 섹션으로 스크롤
function scrollToComments() {
    console.log("📜 댓글 섹션으로 스크롤...");
    
    // 아래로 스크롤하여 댓글 섹션 찾기
    for (var i = 0; i < 5; i++) {
        swipe(500, 1500, 500, 800, 800);
        sleep(1000);
        
        var commentsSection = textContains("댓글").or(textContains("Comments"));
        if (commentsSection.exists()) {
            console.log("✅ 댓글 섹션 발견");
            return true;
        }
    }
    
    console.log("❌ 댓글 섹션을 찾을 수 없음");
    return false;
}

// 댓글 작성
function writeComment(commentText) {
    console.log("✍️ 댓글 작성: " + commentText);
    
    // 댓글 입력 필드 찾기
    var commentField = textContains("댓글 추가").or(textContains("Add a comment"));
    if (commentField.exists()) {
        commentField.click();
        sleep(1000);
        
        // 텍스트 입력
        var textInput = className("EditText");
        if (textInput.exists()) {
            textInput.setText(commentText);
            sleep(500);
            
            // 게시 버튼 클릭
            var postBtn = textContains("게시").or(textContains("Post")).or(idContains("post"));
            if (postBtn.exists()) {
                postBtn.click();
                sleep(2000);
                console.log("✅ 댓글 작성 완료");
                return true;
            }
        }
    }
    
    console.log("❌ 댓글 작성 실패");
    return false;
}

// 기존 댓글에 답글 작성
function replyToComment(replyText, commentIndex) {
    console.log("💭 " + commentIndex + "번째 댓글에 답글 작성: " + replyText);
    
    // 댓글 목록에서 특정 댓글 찾기
    var comments = className("ViewGroup").find();
    if (comments.length > commentIndex) {
        var targetComment = comments[commentIndex];
        
        // 답글 버튼 찾기 (일반적으로 댓글 아래에 있음)
        var replyBtn = targetComment.findOne(textContains("답글").or(textContains("Reply")));
        if (replyBtn && replyBtn.exists()) {
            replyBtn.click();
            sleep(1000);
            
            // 답글 입력 필드
            var replyField = className("EditText");
            if (replyField.exists()) {
                replyField.setText(replyText);
                sleep(500);
                
                // 답글 게시
                var postReplyBtn = textContains("게시").or(textContains("Post"));
                if (postReplyBtn.exists()) {
                    postReplyBtn.click();
                    sleep(2000);
                    console.log("✅ 답글 작성 완료");
                    return true;
                }
            }
        }
    }
    
    console.log("❌ 답글 작성 실패");
    return false;
}

// 좋아요 누르기
function likeVideo() {
    console.log("👍 동영상 좋아요...");
    
    var likeBtn = idContains("like").or(textContains("좋아요"));
    if (likeBtn.exists()) {
        likeBtn.click();
        sleep(1000);
        console.log("✅ 좋아요 완료");
        return true;
    }
    
    console.log("❌ 좋아요 버튼을 찾을 수 없음");
    return false;
}

// 구독하기
function subscribeChannel() {
    console.log("🔔 채널 구독...");
    
    var subscribeBtn = textContains("구독").or(textContains("Subscribe"));
    if (subscribeBtn.exists() && subscribeBtn.clickable()) {
        subscribeBtn.click();
        sleep(1000);
        console.log("✅ 구독 완료");
        return true;
    }
    
    console.log("❌ 구독 버튼을 찾을 수 없거나 이미 구독됨");
    return false;
}

// 메인 자동화 함수
function automateYouTubeActions(videoUrl, actions) {
    console.log("🤖 YouTube 자동화 실행");
    console.log("📺 동영상: " + videoUrl);
    console.log("🎯 작업: " + JSON.stringify(actions));
    
    // 1. YouTube 링크 열기
    if (!openYouTubeLink(videoUrl)) {
        return false;
    }
    
    // 2. 각 작업 실행
    for (var i = 0; i < actions.length; i++) {
        var action = actions[i];
        
        switch (action.type) {
            case "like":
                likeVideo();
                break;
                
            case "subscribe":
                subscribeChannel();
                break;
                
            case "comment":
                if (scrollToComments()) {
                    writeComment(action.text);
                }
                break;
                
            case "reply":
                if (scrollToComments()) {
                    replyToComment(action.text, action.commentIndex || 0);
                }
                break;
                
            case "wait":
                console.log("⏰ " + action.seconds + "초 대기...");
                sleep(action.seconds * 1000);
                break;
        }
        
        // 작업 간 대기
        sleep(randomRangeTime(2, 5));
    }
    
    console.log("✅ YouTube 자동화 완료");
    return true;
}

// 랜덤 시간 생성 (초 단위)
function randomRangeTime(start, end) {
    var range = (end - start) * 1000;
    return Math.floor(Math.random() * range) + start * 1000;
}

// 설정 파일에서 작업 목록 읽기
function loadActionsFromFile() {
    try {
        var configContent = files.read("/sdcard/phoneboard_youtube_config.json");
        return JSON.parse(configContent);
    } catch (e) {
        console.log("❌ 설정 파일 읽기 실패: " + e);
        return null;
    }
}

// 메인 실행 함수
function main() {
    console.log("🚀 YouTube 댓글/답글 자동화 시작");
    
    // 설정 파일에서 작업 목록 로드
    var config = loadActionsFromFile();
    if (!config) {
        console.log("❌ 설정 파일이 없거나 잘못됨");
        files.write("/sdcard/phoneboard_youtube_automation_fail.txt", "CONFIG_ERROR");
        console.hide();
        return;
    }
    
    // 각 동영상에 대해 자동화 실행
    var successCount = 0;
    for (var i = 0; i < config.videos.length; i++) {
        var video = config.videos[i];
        console.log("📹 [" + (i + 1) + "/" + config.videos.length + "] " + video.url);
        
        if (automateYouTubeActions(video.url, video.actions)) {
            successCount++;
        }
        
        // 동영상 간 대기
        if (i < config.videos.length - 1) {
            var waitTime = randomRangeTime(10, 30);
            console.log("⏰ 다음 동영상까지 " + (waitTime / 1000) + "초 대기...");
            sleep(waitTime);
        }
    }
    
    // 결과 저장
    var result = {
        "total": config.videos.length,
        "success": successCount,
        "timestamp": new Date().toISOString()
    };
    
    files.write("/sdcard/phoneboard_youtube_automation_result.json", JSON.stringify(result));
    console.log("🎉 YouTube 자동화 완료: " + successCount + "/" + config.videos.length);
    
    console.hide();
}

// 실행
main();
