import json
import os
from openai import OpenAI

# 读取转录结果
with open("result.json", "r", encoding="utf-8") as f:
    words_data = json.load(f)

# 拼出完整文本
full_text = " ".join(w["text"] for w in words_data)

# 建立词到时间戳的索引（用于关键词匹配）
# 把相邻的词组合成短语，也建立索引
all_words = [(w["text"].strip(), w["start"], w["end"]) for w in words_data]

# 构建全文用于短语搜索
full_text_joined = "".join(w[0] for w in all_words)

def find_phrase_timing(phrase):
    """在转录中查找短语第一次出现的位置和时间"""
    phrase_clean = phrase.replace(" ", "").replace(",", "").replace("。", "").replace("，", "")
    idx = full_text_joined.find(phrase_clean)
    if idx == -1:
        # 尝试逐个词匹配
        chars_found = 0
        for word, start, end in all_words:
            word_clean = word.replace(",", "").replace("。", "").replace("，", "")
            if word_clean in phrase_clean:
                chars_found += len(word_clean)
            if chars_found >= len(phrase_clean) * 0.5:
                return (start, end)
        return None
    # 找到位置后，对应到词的时间戳
    char_count = 0
    for word, start, end in all_words:
        word_clean = word.replace(",", "").replace("。", "").replace("，", "")
        next_count = char_count + len(word_clean)
        if char_count <= idx < next_count:
            return (start, end)
        char_count = next_count
    return None

# 初始化 DeepSeek 客户端
client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

prompt = (
    "你是一个视频剪辑助手。以下是一段口播视频的转录文本，"
    "请找出其中适合配上视觉贴图的关键词，并为每个词写一句贴图搜索描述。"
    "只返回 JSON 数组，不要有任何其他文字。\n\n"
    f"转录文本：{full_text}"
)

response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.3,
)

# 解析 DeepSeek 返回的 JSON
keywords_raw = response.choices[0].message.content.strip()
# 去掉可能的 markdown 代码块标记
if keywords_raw.startswith("```"):
    keywords_raw = keywords_raw.strip("`").strip()
    if keywords_raw.startswith("json"):
        keywords_raw = keywords_raw[4:].strip()

deepseek_keywords = json.loads(keywords_raw)

# 构建最终结果
results = []

for item in deepseek_keywords:
    # DeepSeek 返回的字段名是 keyword / description
    keyword = item.get("keyword", item.get("word", ""))
    desc = item.get("description", item.get("sticker_description", ""))

    timing = find_phrase_timing(keyword)
    if timing:
        results.append({
            "word": keyword,
            "start_time": timing[0],
            "end_time": timing[1],
            "sticker_description": desc,
        })
    else:
        results.append({
            "word": keyword,
            "start_time": 0,
            "end_time": 0,
            "sticker_description": desc,
        })

# 按时间排序
results.sort(key=lambda x: x["start_time"])

# 保存
with open("keywords.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

# 终端打印
print(f"\n共识别 {len(results)} 个视觉关键词：\n")
for r in results:
    if r["start_time"] > 0:
        time_str = f"[{r['start_time']:.2f}s - {r['end_time']:.2f}s]"
    else:
        time_str = "[未匹配到时间]"
    print(f"{time_str:>20s}  {r['word']:>12s}  →  {r['sticker_description']}")

print(f"\n结果已保存到 keywords.json")
