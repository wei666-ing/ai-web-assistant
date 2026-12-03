"""并发压测：验证异步改造是否真的让请求并行处理。

用法：
    python scripts/bench_api.py            # 默认 5 并发
    python scripts/bench_api.py 10         # 10 并发

先起服务（python main.py），再跑这个脚本。

测量方法（很重要，别省）：
  1. 先 warm-up 一次并丢弃：排除 TLS 握手、ChromaDB 首次加载等一次性开销
  2. 基线连测 3 次取中位数：排除偶发网络抖动
  3. 再发 K 个并发
  4. 只要有请求失败，直接中止 —— 分母不可信时不算加速比
"""

import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

BASE = "http://127.0.0.1:8000"
USERNAME = "test_orm"
PASSWORD = "test123456"
QUESTION = "用一句话说明什么是 RAG"


def login():
    r = requests.post(f"{BASE}/login", json={"username": USERNAME, "password": PASSWORD}, timeout=10)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def one_request(headers, _tag=0):
    """发一次 /chat/rag 请求，返回 (耗时, 状态码, 错误信息)"""
    payload = {"messages": [{"role": "user", "content": QUESTION}]}
    start = time.perf_counter()
    try:
        r = requests.post(f"{BASE}/chat/rag", json=payload, headers=headers, timeout=180)
        return time.perf_counter() - start, r.status_code, None
    except Exception as e:
        return time.perf_counter() - start, None, repr(e)


def report_failures(results):
    bad = [(code, err) for _, code, err in results if code != 200]
    if not bad:
        return False
    print(f"有 {len(bad)} 个请求失败：")
    for code, err in bad[:5]:
        print(f"  状态码={code}  错误={err}")
    print("\n→ 中止：失败的样本会让耗时统计失真，不能拿来算加速比。")
    return True


def main():
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 5

    headers = login()
    print(f"登录成功，准备 {k} 个并发请求\n")

    # 0. 预热（结果丢弃）
    print("预热中（结果丢弃）...")
    warm, code, err = one_request(headers)
    if code != 200:
        print(f"预热失败：状态码={code} 错误={err}")
        print("检查：服务是否在运行？账号 test_orm / test123456 是否存在？")
        return
    print(f"预热完成，耗时 {warm:.2f}s\n")

    # 1. 基线：连测 3 次取中位数
    print("测基线（连测 3 次取中位数）...")
    samples = []
    for i in range(3):
        t, code, err = one_request(headers)
        if code != 200:
            print(f"第 {i + 1} 次基线失败：状态码={code} 错误={err}")
            return
        samples.append(t)
        print(f"  第 {i + 1} 次：{t:.2f}s")
    single = statistics.median(samples)
    print(f"基线中位数：{single:.2f}s\n")

    # 2. K 个并发（注意用 lambda 正确传 headers）
    print(f"开始 {k} 个并发 ...")
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=k) as pool:
        results = list(pool.map(lambda i: one_request(headers, i), range(k)))
    total = time.perf_counter() - t0

    print()
    if report_failures(results):
        return

    serial_ideal = single * k
    speedup = serial_ideal / total if total > 0 else 0

    print(f"""
======== 结果 ========
并发数            : {k}
成功 / 总数        : {k}/{k}
基线（中位数）      : {single:.2f}s
串行理论总耗时     : {serial_ideal:.2f}s   （{k} × {single:.2f}）
实际总耗时        : {total:.2f}s
有效并行度        : {speedup:.2f}x

判读：
  - 并行度 > {k * 0.8:.1f} 且 ≤ {k}  → 异步生效，请求真正并行（可以写进简历）
  - 并行度接近 1                   → 串行排队，还有阻塞点
  - 并行度 > {k}                     → 测量有问题，不能采信
""")


if __name__ == "__main__":
    main()
