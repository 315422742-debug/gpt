# Seafood Video Studio（海鲜美食短视频自动化工具）

一个轻量级的 Python 自动化流水线，把「文案与 Flow 提示词生成 → 免费配音与字幕 → 竖屏视频合成」串联在一起。

## 快速试用

```bash
pip install -r requirements.txt
python3 pipeline.py "蒜蓉粉丝蒸波士顿龙虾"
```

输出文件会保存在 `output/` 目录：
- `script.json`：短视频标题、口播文案、海报 Prompt 与分镜视频 Prompt
- `voiceover.mp3`：中文配音（基于 `edge-tts`）
- `subtitles.srt`：同步字幕文件
- `preview.mp4`：9:16 竖屏预览视频（需本机安装 `ffmpeg`）

## 接入大模型 API（可选）

不配置 API Key 时默认使用内置模板离线运行；如需接入 OpenAI / DeepSeek 等兼容接口，设置环境变量即可：

```bash
export OPENAI_API_KEY="你的Key"
export OPENAI_BASE_URL="https://api.deepseek.com/v1"
export OPENAI_MODEL="deepseek-chat"
```
