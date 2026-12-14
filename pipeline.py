import argparse
import asyncio
import json
import os
import subprocess
from pathlib import Path


def generate_content(topic: str) -> dict:
    """Generate short-video script, tags, and Flow/image prompts.
    Uses OpenAI-compatible API if OPENAI_API_KEY is set; otherwise uses a built-in seafood template.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    if api_key:
        try:
            import urllib.request

            prompt = (
                f"为海鲜美食短视频账号创作一期主题为「{topic}」的内容，严格返回 JSON：\n"
                '{"title": "吸引人的标题", "narration": "100字左右口播文案", '
                '"poster_prompt": "英文海报Prompt", "video_prompts": ["分镜1英文Prompt", "分镜2英文Prompt"]}'
            )
            req = urllib.request.Request(
                f"{base_url.rstrip('/')}/chat/completions",
                data=json.dumps(
                    {
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.7,
                    }
                ).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                text = data["choices"][0]["message"]["content"].strip()
                text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                return json.loads(text)
        except Exception as exc:
            print(f"[提示] 在线模型调用失败，已切换为本地模板模式: {exc}")

    return {
        "title": f"在家做出饭店级「{topic}」，鲜掉眉毛！",
        "narration": (
            f"今天教大家做一道超下饭的{topic}。"
            "海鲜一定要挑鲜活的，处理干净后大火快蒸锁住原汁原味。"
            "最后浇上一勺热油激香蒜蓉和葱花，鲜嫩弹牙，一口下去太满足了！"
        ),
        "poster_prompt": (
            f"Close-up food photography of {topic}, steaming hot, glistening garlic oil, "
            "fresh scallions, dark slate table, dramatic studio lighting, 8k, appetizing"
        ),
        "video_prompts": [
            f"Cinematic macro shot of fresh seafood preparation for {topic}, slow motion, 4k",
            f"Sizzling hot oil poured over steamed {topic} with garlic and scallions, steam rising, 4k",
        ],
    }


async def synthesize_voice(text: str, audio_path: Path, srt_path: Path, voice: str) -> bool:
    """Synthesize Chinese voiceover and .srt subtitles using edge-tts."""
    try:
        import edge_tts

        communicate = edge_tts.Communicate(text, voice)
        submaker = edge_tts.SubMaker()
        with open(audio_path, "wb") as audio_file:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_file.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    submaker.feed(chunk)
        srt_path.write_text(submaker.get_srt(), encoding="utf-8")
        return True
    except Exception as exc:
        print(f"[提示] edge-tts 配音跳过（{exc}）")
        return False


def build_demo_video(audio_path: Path, video_path: Path) -> bool:
    """Create a 9:16 vertical demo video with ffmpeg if installed."""
    if not audio_path.exists():
        return False
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=#18181b:s=1080x1920:r=30",
        "-i",
        str(audio_path),
        "-shortest",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(video_path),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as exc:
        print(f"[提示] ffmpeg 合成跳过（{exc}）")
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="海鲜美食短视频自动化流水线（试用版）")
    parser.add_argument("topic", nargs="?", default="蒜蓉粉丝蒸波士顿龙虾", help="菜名或视频主题")
    parser.add_argument("--voice", default="zh-CN-YunxiNeural", help="edge-tts 配音音色")
    parser.add_argument("--out", default="output", help="输出目录")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"1. 正在生成文案与 Flow 提示词：{args.topic}")
    content = generate_content(args.topic)
    (out_dir / "script.json").write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")

    audio_path = out_dir / "voiceover.mp3"
    srt_path = out_dir / "subtitles.srt"
    video_path = out_dir / "preview.mp4"

    print("2. 正在生成配音与字幕...")
    has_audio = asyncio.run(synthesize_voice(content["narration"], audio_path, srt_path, args.voice))

    if has_audio:
        print("3. 正在合成 9:16 竖屏预览视频...")
        build_demo_video(audio_path, video_path)

    print(f"\n完成！输出文件保存在: {out_dir.resolve()}")
    print(f"- 标题: {content['title']}")
    print(f"- 文案与提示词: {out_dir / 'script.json'}")
    if has_audio:
        print(f"- 配音: {audio_path}")
        print(f"- 字幕: {srt_path}")
    if video_path.exists():
        print(f"- 预览视频: {video_path}")


if __name__ == "__main__":
    main()
