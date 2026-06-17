import gradio as gr
import subprocess
import json
import os
import sys
import shutil

os.environ.setdefault("PATH", "")
os.environ["PATH"] = os.path.abspath(".") + os.pathsep + os.environ["PATH"]
PYTHON = sys.executable
KW_FILE = "keywords.json"


def load_keywords():
    if not os.path.exists(KW_FILE):
        return None
    with open(KW_FILE, encoding="utf-8") as f:
        kws = json.load(f)
    return [[kw["word"], kw["start_time"], kw["end_time"], kw["sticker_description"]] for kw in kws]


def run_pipeline(video_path, progress=gr.Progress()):
    try:
        if not video_path:
            return None, "请先上传视频"
        shutil.copy2(video_path, "test.mp4")

        progress(0.3, desc="语音识别中…")
        r = subprocess.run([PYTHON, "transcribe.py"], capture_output=True, text=True, timeout=900)
        if r.returncode:
            return None, f"识别失败: {r.stderr[-200:]}"

        progress(0.7, desc="分析关键词中…")
        r = subprocess.run([PYTHON, "analyze.py"], capture_output=True, text=True, timeout=180)
        if r.returncode:
            return None, f"分析失败: {r.stderr[-200:]}"

        if not os.path.exists(KW_FILE):
            return None, "未生成 keywords.json"

        with open(KW_FILE, encoding="utf-8") as f:
            kws = json.load(f)

        data = [[kw["word"], kw["start_time"], kw["end_time"], kw["sticker_description"]] for kw in kws]
        return data, f"完成！识别了 {len(kws)} 个关键词"

    except Exception as e:
        return None, f"错误: {e}"


def save_adjustments(data):
    """data 可能是 list of lists 或 pandas DataFrame"""
    import sys
    sys.stdout.reconfigure(encoding="utf-8")

    # 打印类型确认
    print(f"DEBUG: type={type(data).__name__}")

    # 统一转成 list of lists
    if hasattr(data, "values"):
        rows = data.values.tolist()
    elif isinstance(data, list):
        rows = data
    else:
        return f"未知数据格式: {type(data).__name__}"

    keywords = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 4:
            continue
        try:
            keywords.append({
                "word": str(row[0]),
                "start_time": float(row[1]),
                "end_time": float(row[2]),
                "sticker_description": str(row[3]),
            })
        except (ValueError, TypeError):
            continue

    with open(KW_FILE, "w", encoding="utf-8") as f:
        json.dump(keywords, f, ensure_ascii=False, indent=2)

    return f"已保存 {len(keywords)} 个关键词到 keywords.json"


with gr.Blocks(title="关键词贴图工具") as app:
    gr.Markdown("# 视频关键词贴图工具")

    video_input = gr.File(label="上传 MP4 视频", file_types=[".mp4"], file_count="single")
    status = gr.Textbox(label="状态", value="等待上传…", interactive=False, max_lines=2)

    gr.Markdown("---")
    gr.Markdown("### 关键词列表（双击单元格编辑，不需要的行直接删掉整行即可）")

    kw_table = gr.Dataframe(
        headers=["关键词", "开始时间", "结束时间", "贴图描述"],
        datatype=["str", "number", "number", "str"],
        column_count=(4, "fixed"),
        interactive=True,
        row_count=(0, "dynamic"),
    )

    save_btn = gr.Button("保存调整", variant="primary")
    save_msg = gr.Textbox(value="", interactive=False, max_lines=1, show_label=False)

    app.load(fn=load_keywords, inputs=[], outputs=kw_table)
    video_input.upload(fn=run_pipeline, inputs=[video_input], outputs=[kw_table, status])
    save_btn.click(fn=save_adjustments, inputs=[kw_table], outputs=[save_msg])

if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", server_port=7860, share=False)
