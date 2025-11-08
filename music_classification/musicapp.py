import gradio as gr
from transformers import pipeline

# 初始化分类器（只加载一次）
classifier = pipeline(
    "audio-classification",
    model="duysal/distilhubert-finetuned-gtzan-5-epochs-finetuned-gtzan-finetuned-gtzan"
)

def classify_music(audio_file):
    # audio_file 是 Gradio 上传后的临时路径（str）
    results = classifier(audio_file)
    
    # 按 score 降序排序（确保 top-1 是第一个）
    results = sorted(results, key=lambda x: x['score'], reverse=True)
    
    top = results[0]
    top_html = f"""
    <div style="text-align: center; padding: 20px; background-color: #e6f7ff; border-radius: 10px; margin-bottom: 20px;">
        <h2 style="color: #1890ff; margin: 0;">{top['label']}</h2>
        <p style="font-size: 1.1em; color: #555;">置信度: {top['score']:.2%}</p>
    </div>
    """
    
    # 其他结果（小字）
    other_html = "<div style='font-size: 0.9em; color: #666; line-height: 1.6;'>"
    for res in results[1:]:
        other_html += f"<div>{res['label']}: {res['score']:.2%}</div>"
    other_html += "</div>"
    
    return top_html + other_html

# 构建 Gradio 界面
with gr.Blocks(title="音乐流派分类器") as demo:
    gr.Markdown("## 🎵 10月24日演示：音乐流派分类器")
    gr.Markdown("拖拽音频文件（支持 .mp3, .wav, .flac 等），点击按钮进行分类")
    
    audio_input = gr.Audio(type="filepath", label="上传音频文件")
    classify_btn = gr.Button("分类音乐类别", variant="primary")
    output = gr.HTML(label="分类结果")
    
    classify_btn.click(fn=classify_music, inputs=audio_input, outputs=output)

# 启动
if __name__ == "__main__":
    demo.launch()