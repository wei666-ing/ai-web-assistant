"""判断 /chat/stream 到底是真流式还是假流式。

原理：真的流式，第一个字会在很短时间内到达，后面的字陆续到达；
假流式（或者被缓冲了），所有内容会在最后一次性到达。

用法：
    python check_stream.py                  # 用默认账号
    python check_stream.py 用户名 密码

（需要服务已经在 http://127.0.0.1:8000 跑着）
"""

import sys
import time

import requests

BASE = "http://127.0.0.1:8000"
USERNAME = sys.argv[1] if len(sys.argv) > 1 else "test_orm"
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "test123456"
QUESTION = "用三句话介绍一下你自己"


def main():
    # 1. 登录拿 token
    r = requests.post(f"{BASE}/login", json={"username": USERNAME, "password": PASSWORD}, timeout=10)
    if r.status_code != 200:
        print(f"❌ 登录失败 [{r.status_code}] {r.text[:200]}")
        return
    token = r.json()["access_token"]
    print(f"✅ 登录成功，账号 {USERNAME}\n")

    # 2. 发流式请求，记录每个分片到达的时刻
    payload = {"messages": [{"role": "user", "content": QUESTION}]}
    headers = {"Authorization": f"Bearer {token}"}

    t0 = time.perf_counter()
    first_at = None
    total_chars = 0
    chunks = []

    with requests.post(f"{BASE}/chat/stream", json=payload, headers=headers,
                       stream=True, timeout=120) as resp:
        if resp.status_code != 200:
            print(f"❌ 请求失败 [{resp.status_code}] {resp.text[:300]}")
            return
        for raw in resp.iter_content(chunk_size=None):
            if not raw:
                continue
            now = time.perf_counter() - t0
            if first_at is None:
                first_at = now
            text = raw.decode("utf-8", "replace")
            total_chars += len(text)
            chunks.append(now)
            preview = text.replace("\n", " ")[:20]
            print(f"  +{now:6.2f}s  收到 {len(text):3d} 字  「{preview}」")

    end = time.perf_counter() - t0
    print(f"\n首字延迟：{first_at:.2f}s    总耗时：{end:.2f}s    共收到 {total_chars} 字 / {len(chunks)} 个分片")

    if first_at is not None and first_at < 1.5 and end - first_at > 0.5:
        print("\n✅ 这是真流式：第一个字很快就到了，后面的字陆续到达。")
    elif len(chunks) <= 1:
        print("\n⚠️ 所有内容一次性到达，看起来没有流式效果（可能是缓冲，或后端没在 yield）。")
    else:
        print("\n🤔 收到了多个分片，但首字偏慢，可能是网络延迟或模型响应慢。")


if __name__ == "__main__":
    main()
