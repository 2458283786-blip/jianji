import os
import sys

# 确保 ffmpeg 在 PATH 中
os.environ.setdefault("PATH", "")
os.environ["PATH"] = os.path.abspath(".") + os.pathsep + os.environ["PATH"]

import whisper
import json

model = whisper.load_model("small")
result = model.transcribe("test.mp4", word_timestamps=True)

segments = result["segments"]
words_data = []

for seg in segments:
    for word_info in seg.get("words", []):
        word_entry = {
            "text": word_info["word"],
            "start": word_info["start"],
            "end": word_info["end"],
        }
        words_data.append(word_entry)
        print(f"{word_info['start']:.2f}s -> {word_info['end']:.2f}s : {word_info['word']}")

with open("result.json", "w", encoding="utf-8") as f:
    json.dump(words_data, f, ensure_ascii=False, indent=2)

print(f"\n共识别 {len(words_data)} 个词语，结果已保存到 result.json")
