import asyncio
import websockets
import laixi


async def command(url, cmdStr):
    async with websockets.connect(url) as websocket:
        await websocket.send(cmdStr)
        print("发送cmd", cmdStr)
        while True:
            recv_text = await websocket.recv()
            print(">{}".format(recv_text))


# 发送指定设备toast消息
asyncio.get_event_loop().run_until_complete(
    command('ws://127.0.0.1:22221',
            laixi.toastMsg('This is wsapi-demo from Python.'))
)

# 查询符合关键词包名
# asyncio.get_event_loop().run_until_complete(
#     command('ws://127.0.0.1:22221',
#             laixi.listKeywordPackages('laixi'))
# )

# 运行指定包名的程序
# asyncio.get_event_loop().run_until_complete(
#     command('ws://127.0.0.1:22221',
#             laixi.launchApp('youhu.laixijs'))
# )

# 触屏操作
# asyncio.get_event_loop().run_until_complete(
#     command('ws://127.0.0.1:22221',
#             laixi.pointEvent('all', 7))
# )
