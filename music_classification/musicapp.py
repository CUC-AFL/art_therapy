# app.py
import os
import uuid
from flask import Flask, request, render_template_string

# ===== 仅在首次下载模型时需要代理 =====
# 若你已缓存模型，可完全离线运行，无需代理
from transformers import pipeline

print("Loading model...")
classifier = pipeline(
    "audio-classification",
    model="duysal/distilhubert-finetuned-gtzan-5-epochs-finetuned-gtzan-finetuned-gtzan",
    device="cpu"
)
print("✅ Model loaded.")

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20MB

# ===== HTML 模板（内联 Tailwind 风格，无外部依赖）=====
HTML = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>🎵 音乐流派识别器</title>
  <style>
    /* 极简 Tailwind 风格内联 */
    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: linear-gradient(135deg, #f0f9ff 0%, #e6f7ff 100%);
      margin: 0;
      padding: 0;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
    }
    .container {
      max-width: 600px;
      width: 90%;
      background: white;
      border-radius: 16px;
      box-shadow: 0 10px 30px rgba(0,0,0,0.08);
      padding: 32px;
      text-align: center;
    }
    h1 {
      font-size: 28px;
      font-weight: 700;
      color: #1d4ed8;
      margin-bottom: 8px;
    }
    .subtitle {
      color: #64748b;
      margin-bottom: 24px;
    }
    .upload-box {
      border: 2px dashed #cbd5e1;
      border-radius: 12px;
      padding: 24px;
      margin: 20px 0;
      background: #fafafa;
      transition: all 0.2s;
    }
    .upload-box.dragover {
      border-color: #3b82f6;
      background: #eff6ff;
    }
    .file-input {
      display: none;
    }
    .upload-label {
      display: inline-block;
      padding: 10px 20px;
      background: #dbeafe;
      color: #1d4ed8;
      border-radius: 8px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.2s;
    }
    .upload-label:hover {
      background: #bfdbfe;
    }
    button {
      background: #3b82f6;
      color: white;
      border: none;
      padding: 12px 28px;
      font-size: 16px;
      font-weight: 600;
      border-radius: 10px;
      cursor: pointer;
      transition: background 0.2s;
      margin-top: 10px;
    }
    button:hover {
      background: #2563eb;
    }
    button:disabled {
      background: #94a3b8;
      cursor: not-allowed;
    }
    .result-card {
      background: #f0f9ff;
      border-left: 4px solid #3b82f6;
      padding: 16px;
      border-radius: 8px;
      text-align: left;
      margin-top: 24px;
    }
    .top-label {
      font-size: 20px;
      font-weight: 700;
      color: #1e40af;
      margin: 0 0 8px;
    }
    .confidence {
      color: #334155;
      font-size: 14px;
      margin-bottom: 12px;
    }
    .other-results {
      font-size: 13px;
      color: #64748b;
      line-height: 1.5;
    }
    .spinner {
      width: 24px;
      height: 24px;
      border: 3px solid rgba(59, 130, 246, 0.3);
      border-top: 3px solid #3b82f6;
      border-radius: 50%;
      animation: spin 1s linear infinite;
      margin: 0 auto;
      display: none;
    }
    @keyframes spin {
      0% { transform: rotate(0deg); }
      100% { transform: rotate(360deg); }
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>🎵 音乐流派识别器</h1>
    <p class="subtitle">上传一段音频，AI 将为你识别其音乐风格</p>

    <div class="upload-box" id="dropZone">
      <input type="file" id="audioFile" class="file-input" accept="audio/*" />
      <label for="audioFile" class="upload-label">选择音频文件</label>
      <p style="margin-top: 12px; font-size:14px; color:#94a3b8;">支持 MP3, WAV, FLAC 等格式（建议 ≤15 秒）</p>
    </div>

    <button id="submitBtn" onclick="predict()">识别音乐</button>
    <div class="spinner" id="spinner"></div>
    <div id="result"></div>
  </div>

  <script>
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('audioFile');
    const submitBtn = document.getElementById('submitBtn');
    const spinner = document.getElementById('spinner');
    const resultDiv = document.getElementById('result');

    // 拖拽上传支持
    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropZone.classList.add('dragover');
    });
    dropZone.addEventListener('dragleave', () => {
      dropZone.classList.remove('dragover');
    });
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropZone.classList.remove('dragover');
      if (e.dataTransfer.files.length) {
        fileInput.files = e.dataTransfer.files;
      }
    });

    async function predict() {
      const file = fileInput.files[0];
      if (!file) {
        alert('请先选择一个音频文件');
        return;
      }

      const formData = new FormData();
      formData.append('audio', file);

      submitBtn.disabled = true;
      spinner.style.display = 'block';
      resultDiv.innerHTML = '';

      try {
        const res = await fetch('/predict', {
          method: 'POST',
          body: formData
        });
        const html = await res.text();
        resultDiv.innerHTML = html;
      } catch (err) {
        resultDiv.innerHTML = `<div style="color:red; margin-top:16px;">❌ 请求失败: ${err.message}</div>`;
      } finally {
        spinner.style.display = 'none';
        submitBtn.disabled = false;
      }
    }
  </script>
</body>
</html>
'''

@app.route('/')
def index():
    return HTML

@app.route('/predict', methods=['POST'])
def predict():
    audio = request.files.get('audio')
    if not audio or not audio.filename:
        return "<div style='color:red;'>⚠️ 未收到音频文件</div>"

    # 生成唯一临时文件名
    ext = audio.filename.rsplit('.', 1)[-1] if '.' in audio.filename else 'wav'
    temp_path = f"temp_{uuid.uuid4().hex}.{ext}"
    
    try:
        audio.save(temp_path)
        results = classifier(temp_path)
        results = sorted(results, key=lambda x: x['score'], reverse=True)

        top = results[0]
        html = f'''
        <div class="result-card">
          <div class="top-label">{top['label']}</div>
          <div class="confidence">置信度: {top['score']:.2%}</div>
          <div class="other-results">
        '''
        for res in results[1:4]:  # 只显示前3个其他结果
            html += f"{res['label']}: {res['score']:.2%}<br>"
        html += '''
          </div>
        </div>
        '''
        return html
    except Exception as e:
        return f'<div style="color:red; margin-top:16px;">❌ 识别失败: {str(e)}</div>'
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

if __name__ == '__main__':
    print("🎧 服务启动中... 请访问 http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, debug=False)