r"""上传文件并计时，用来验证 /upload 的「异步 + 批量向量化」改造效果。

用法：
    python check_upload.py 文件路径
    python check_upload.py 文件路径 用户名 密码

例子：
    python check_upload.py C:\Users\wei\Downloads\我的简历.pdf
    python check_upload.py knowledge.txt test_orm test123456
"""

import os
import sys
import time

import requests

BASE = "http://127.0.0.1:8000"


def main():
    if len(sys.argv) < 2:
        print("用法: python check_upload.py <文件路径> [用户名] [密码]")
        return

    path = sys.argv[1]
    username = sys.argv[2] if len(sys.argv) > 2 else "test_orm"
    password = sys.argv[3] if len(sys.argv) > 3 else "test123456"

    if not os.path.exists(path):
        print(f"找不到文件：{path}")
        return

    size_kb = os.path.getsize(path) / 1024
    print(f"文件：{os.path.basename(path)}  ({size_kb:.1f} KB)")

    # 1. 登录
    r = requests.post(f"{BASE}/login", json={"username": username, "password": password}, timeout=10)
    if r.status_code != 200:
        print(f"登录失败 [{r.status_code}] {r.text[:200]}")
        return
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    print(f"登录成功：{username}\n")

    # 2. 上传并计时
    start = time.perf_counter()
    with open(path, "rb") as f:
        resp = requests.post(
            f"{BASE}/upload",
            files={"file": (os.path.basename(path), f)},
            headers=headers,
            timeout=300,
        )
    elapsed = time.perf_counter() - start

    print(f"HTTP {resp.status_code}    耗时 {elapsed:.2f}s")
    try:
        data = resp.json()
    except Exception:
        print(resp.text[:500])
        return

    print(f"返回：{data}")

    if data.get("success"):
        import re
        m = re.search(r"(\d+)", data.get("message", ""))
        if m:
            n = int(m.group(1))
            print(f"\n共 {n} 条片段，平均每条 {elapsed / max(n, 1) * 1000:.0f} ms")
            print(f"对比：改造前是每条一次请求（约 300ms/条），预计 {n * 0.3:.1f}s")
    else:
        print("\n上传失败，看运行 uvicorn 那个终端里的 traceback。")


if __name__ == "__main__":
    main()
