"""一键验收脚本：不依赖 /docs（swagger UI 走外网 CDN，被墙就白屏）

用法：
    python check_api.py                      # 用默认账号
    python check_api.py 用户名 密码            # 指定账号

它会依次跑：注册 → 登录 → 存一条消息 → 查历史，四步全绿就说明 ORM 重构没问题。
"""

import sys
import requests

BASE = "http://127.0.0.1:8000"
USERNAME = sys.argv[1] if len(sys.argv) > 1 else "test_orm"
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "test123456"


def ok(label, resp, expect=200):
    flag = "✅" if resp.status_code == expect else "❌"
    print(f"{flag} {label}  [{resp.status_code}]")
    if resp.status_code != expect:
        print("   ", resp.text[:300])
    return resp


def main():
    print(f"=== 目标账号：{USERNAME} ===")

    # 1. 注册（已存在会返回 400，属正常，继续往下走）
    r = requests.post(f"{BASE}/register", json={"username": USERNAME, "password": PASSWORD})
    if r.status_code == 200:
        print(f"✅ 注册成功  [{r.status_code}]")
    elif r.status_code == 400:
        print(f"ℹ️  账号已存在，跳过注册  [{r.status_code}] {r.json().get('detail', '')}")
    else:
        print(f"❌ 注册异常  [{r.status_code}] {r.text[:300]}")
        return

    # 2. 登录，拿 token
    r = ok("登录", requests.post(f"{BASE}/login", json={"username": USERNAME, "password": PASSWORD}))
    if r.status_code != 200:
        return
    token = r.json().get("access_token")
    if not token:
        print("❌ 登录返回里没有 access_token")
        return
    print(f"    token 前 20 位：{token[:20]}...")
    headers = {"Authorization": f"Bearer {token}"}

    # 3. 不带 token 查历史，必须是 401（验证守卫没被改坏）
    r = ok("未登录访问 /history（应 401）", requests.get(f"{BASE}/history"), expect=401)

    # 4. 存一条消息
    content = "ORM 验收测试消息"
    r = ok("存消息 /save_message",
           requests.post(f"{BASE}/save_message", params={"role": "user", "content": content}, headers=headers))

    # 5. 查历史，必须包含刚才那条
    r = ok("查历史 /history", requests.get(f"{BASE}/history", headers=headers))
    if r.status_code == 200:
        rows = r.json()
        found = any(m.get("content") == content for m in rows)
        print(f"   共 {len(rows)} 条记录")
        if found:
            print("✅ 刚存的消息能在历史里查到 —— 写入和读取都通了")
        else:
            print("❌ 历史里找不到刚存的消息")
            print("   返回结构检查：", type(rows).__name__, rows[:1] if rows else "空数组")

    print("\n=== 验收结束 ===")


if __name__ == "__main__":
    main()
