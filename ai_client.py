import os
from openai import OpenAI, AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")

# ---------- 同步客户端（/chat/rag 还在用，暂时保留） ----------
client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com/v1"
)

# ---------- 异步客户端（/chat/stream 用这个） ----------
aclient = AsyncOpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com/v1"
)


def ask_deepseek(messages):
    """同步非流式对话：给还没异步化的 /chat/rag 用"""
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"请求失败: {e}")
        return None


async def ask_deepseek_async(messages):
    """异步非流式对话：/chat/rag 用"""
    try:
        response = await aclient.chat.completions.create(
            model="deepseek-chat",
            messages=messages
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"请求失败: {e}")
        return None


async def ask_deepseek_stream_async(messages):
    """异步流式对话：async def + await + async for，三者缺一不可"""
    try:
        # ① await 之后才拿到真正的流对象
        stream = await aclient.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            stream=True
        )
        # ② 异步流只能用 async for 迭代，变量名与上面保持一致
        async for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content
    except Exception as e:
        yield f"\n[流式请求失败: {e}]"

async def ask_deepseek_async(messages):
    """异步非流式对话：async def + await"""
    try:
        response = await aclient.chat.completions.create(
            model="deepseek-chat",
            messages=messages
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"请求失败: {e}")
        return None