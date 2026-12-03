"""重建知识库：读取 knowledge.txt → 切分 → 批量向量化 → 写入 ChromaDB。

用法（在项目根目录执行）：
    python build_rag.py
"""

import asyncio
import os

import chromadb
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
bailian_key = os.getenv("BAILIAN_API_KEY")

bailian = AsyncOpenAI(
    api_key=bailian_key,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


async def get_embeddings(texts):
    """批量向量化：一次请求拿回多条向量（注意 model 名是 text-，不是 test-）"""
    resp = await bailian.embeddings.create(
        model="text-embedding-v3",
        input=texts,
    )
    data = sorted(resp.data, key=lambda d: d.index)
    return [d.embedding for d in data]


async def build_knowledge_base():
    client = chromadb.PersistentClient(path=os.path.join(BASE_DIR, "chroma_db"))
    collection = client.get_or_create_collection(name="my_knowledge")

    path = os.path.join(BASE_DIR, "knowledge.txt")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    chunks = [chunk.strip() for chunk in content.split("。") if chunk.strip()]
    print(f"共读取到 {len(chunks)} 个文本片段，准备向量化入库...")

    # 分批向量化：百炼单次最多 10 条
    BATCH_SIZE = 10
    vectors = []
    for i in range(0, len(chunks), BATCH_SIZE):
        vectors.extend(await get_embeddings(chunks[i:i + BATCH_SIZE]))

    # 用 upsert 而不是 add：重复运行时会覆盖旧记录，不会因为 id 冲突报错
    collection.upsert(
        ids=[f"id_{i}" for i in range(len(chunks))],
        documents=chunks,
        embeddings=vectors,
    )

    print(f"🎉 知识库构建完成，共入库 {len(chunks)} 条（集合当前总数：{collection.count()}）")


if __name__ == "__main__":
    asyncio.run(build_knowledge_base())
