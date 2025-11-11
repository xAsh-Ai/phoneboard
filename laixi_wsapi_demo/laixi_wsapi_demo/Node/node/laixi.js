/**
 * 发送指定设备toast消息
 * @param {*} msg 
 * @param {*} deviceIds 
 * @returns 
 */
module.exports.toastMsg = (msg = "这是来喜弹出的一个Toast提示", deviceIds = "all") => {
    return JSON.stringify({
        "action": "Toast",
        "comm": {
            "deviceIds": deviceIds,
            "content": "这是来喜弹出的一个Toast提示",

        }
    })
}

/**
 * 通过app名称直接启动app
 * @param {*} appName 
 * @param {*} deviceIds 
 * @returns 
 */
module.exports.launchApp = (appName, deviceIds = "all") => {
    return JSON.stringify({
        "action": "ADB",
        "comm": {
            "deviceIds": deviceIds,
            "command": "adb shell monkey -p " + appName + " -c android.intent.category.LAUNCHER 1",
        }
    })
}


/**
 * 触屏操作
 * @param {*} deviceIds 设备id 全部则 all
 * @param {*} mask //0按下 1移动 2松开 3鼠标右键 4滚轮向上 5滚轮向下 6上滑 7下滑 8左滑 9右滑
 * @param {*} x 坐标  百分比
 * @param {*} y 坐标  百分比
 * @param {*} endx 终止坐标  百分比
 * @param {*} endy 终止坐标  百分比
 * @param {*} delta 滚动参数 上 -2   下 2
 * @returns 
 */
module.exports.pointEvent = (deviceIds, mask, x = "0.5", y = "0.5", endx = "0", endy = "0", delta = "2") => {
    return JSON.stringify({
        "action": "PointerEvent",
        "comm": {
            "deviceIds": deviceIds, //设备id
            "mask": mask, //0按下 1移动 2松开 3鼠标右键 4滚轮向上 5滚轮向下 6上滑 7下滑 8左滑 9右滑
            "x": x,
            "y": y,
            "endx": endx,
            "endy": endy,
            "delta": delta,
        }
    })
}


/**
 * 列出关键词包名
 * @param {*} keyword 
 * @param {*} deviceIds 
 * @returns 
 */
module.exports.listKeywordPackages = (keyword, deviceIds = "all") => {
    return JSON.stringify({
        "action": "ADB",
        "comm": {
            "deviceIds": deviceIds,
            "command": "pm list package | grep " + keyword
        }
    })
}