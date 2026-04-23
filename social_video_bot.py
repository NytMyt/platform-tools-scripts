from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import tempfile
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import edge_tts
import requests
from dotenv import load_dotenv
from moviepy import (
    AudioFileClip,
    CompositeAudioClip,
    CompositeVideoClip,
    ImageClip,
    VideoFileClip,
    afx,
    concatenate_videoclips,
)
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
DEFAULT_FPS = 24
BODY_MAX_CHARS = 140
YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OPENROUTER_MODEL = "deepseek/deepseek-chat-v3-0324:free"
DEFAULT_HUGGINGFACE_TEXT_MODEL = "HuggingFaceH4/zephyr-7b-beta"
DEFAULT_HUGGINGFACE_IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"
DEFAULT_OLLAMA_MODEL = "llama3.1:8b"
DEFAULT_POLLINATIONS_IMAGE_MODEL = "flux"


@dataclass
class ScriptBundle:
    title: str
    description: str
    hashtags: list[str]
    script: str


@dataclass
class RenderSpec:
    width: int
    height: int
    fps: int
    label: str


@dataclass
class ScenePlan:
    narration: str
    visual_prompt: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a polished short-form video and optionally upload it."
    )
    parser.add_argument("--title", help="Video title.")
    parser.add_argument("--description", default="", help="Video description.")
    parser.add_argument("--hashtags", default="", help="Space-separated hashtags.")
    parser.add_argument("--text", help="Raw script text.")
    parser.add_argument("--text-file", help="Path to a UTF-8 text file.")
    parser.add_argument("--topic", help="Topic used to generate a script with AI.")
    parser.add_argument(
        "--generate-script",
        action="store_true",
        help="Use OpenAI or Gemini to generate a title, description, hashtags, and script from --topic.",
    )
    parser.add_argument(
        "--ai-provider",
        choices=["auto", "openai", "gemini", "openrouter", "huggingface", "ollama"],
        default=os.getenv("VIDEO_BOT_AI_PROVIDER", "openai"),
        help="Which AI provider to use when generating a script.",
    )
    parser.add_argument(
        "--ai-model",
        default="",
        help="Optional AI model override. Uses provider defaults when empty.",
    )
    parser.add_argument(
        "--duration-seconds",
        type=int,
        default=int(os.getenv("VIDEO_BOT_DURATION_SECONDS", "35")),
        help="Target duration for AI-generated scripts.",
    )
    parser.add_argument(
        "--platform",
        choices=["render", "youtube", "tiktok", "all"],
        default="render",
        help="What to do after generating the video.",
    )
    parser.add_argument(
        "--output",
        default="output/social_video.mp4",
        help="Output mp4 path.",
    )
    parser.add_argument(
        "--resolution",
        choices=["vertical", "vertical-4k", "landscape", "landscape-4k"],
        default=os.getenv("VIDEO_BOT_RESOLUTION", "vertical"),
        help="Video resolution preset.",
    )
    parser.add_argument(
        "--voice",
        default=os.getenv("VIDEO_BOT_TTS_VOICE", "vi-VN-HoaiMyNeural"),
        help="Edge TTS voice name.",
    )
    parser.add_argument(
        "--privacy",
        choices=["private", "public", "unlisted"],
        default=os.getenv("YOUTUBE_PRIVACY_STATUS", "private"),
        help="YouTube privacy status.",
    )
    parser.add_argument(
        "--background-image",
        default=os.getenv("VIDEO_BOT_BACKGROUND_IMAGE", ""),
        help="Optional background image used behind the text cards.",
    )
    parser.add_argument(
        "--auto-background",
        action="store_true",
        help="Generate an AI background image automatically when --background-image is not provided.",
    )
    parser.add_argument(
        "--visual-provider",
        choices=["auto", "none", "pollinations", "huggingface"],
        default=os.getenv("VIDEO_BOT_VISUAL_PROVIDER", "auto"),
        help="AI provider for background image generation.",
    )
    parser.add_argument(
        "--background-style",
        default=os.getenv("VIDEO_BOT_BACKGROUND_STYLE", "cinematic, premium, modern, glowing accents"),
        help="Style prompt used when generating AI backgrounds.",
    )
    parser.add_argument(
        "--scene-visuals",
        action="store_true",
        help="Generate one AI image per script scene instead of using one shared background.",
    )
    parser.add_argument(
        "--photorealistic",
        action="store_true",
        help="Bias AI image prompts toward realistic cinematic action scenes.",
    )
    parser.add_argument(
        "--background-music",
        default=os.getenv("VIDEO_BOT_BACKGROUND_MUSIC", ""),
        help="Optional background music file.",
    )
    parser.add_argument(
        "--music-volume",
        type=float,
        default=float(os.getenv("VIDEO_BOT_MUSIC_VOLUME", "0.12")),
        help="Background music volume scale between 0.0 and 1.0.",
    )
    parser.add_argument(
        "--no-subtitles",
        action="store_true",
        help="Disable burnt-in subtitles.",
    )
    parser.add_argument(
        "--youtube-auth-only",
        action="store_true",
        help="Run YouTube OAuth once and save the token, then exit.",
    )
    parser.add_argument(
        "--check-tiktok",
        action="store_true",
        help="Open TikTok upload page with the configured Chrome profile and verify selectors, then exit.",
    )
    return parser.parse_args()


def prompt_if_missing(args: argparse.Namespace) -> argparse.Namespace:
    if args.youtube_auth_only or args.check_tiktok:
        return args

    needs_content = not any([args.text, args.text_file, args.topic])
    if not needs_content and (args.title or args.generate_script or args.topic):
        return args

    print("Interactive mode: fill the missing fields below.")

    if needs_content:
        seed_value = normalize_whitespace(input("Text file path / direct text / topic: "))
        if seed_value and Path(seed_value).exists():
            args.text_file = seed_value
        elif seed_value:
            use_ai = normalize_whitespace(input("Generate full script from this topic with AI? [y/N]: ")).lower()
            if use_ai in {"y", "yes"}:
                args.topic = seed_value
                args.generate_script = True
            else:
                args.text = seed_value

    if args.generate_script and not args.topic:
        while not args.topic:
            args.topic = normalize_whitespace(input("Topic for AI script: "))

    if not args.title and not args.generate_script and not args.topic:
        while not args.title:
            args.title = normalize_whitespace(input("Title: "))

    if not args.description:
        args.description = normalize_whitespace(input("Description (optional): "))

    if not args.hashtags:
        args.hashtags = normalize_whitespace(input("Hashtags (optional): "))

    if args.platform == "render":
        platform_value = normalize_whitespace(
            input("Platform [render/youtube/tiktok/all] (Enter = render): ")
        ).lower()
        if platform_value in {"render", "youtube", "tiktok", "all"}:
            args.platform = platform_value

    if not args.background_image:
        args.background_image = normalize_whitespace(input("Background image path (optional): "))

    if not args.background_music:
        args.background_music = normalize_whitespace(input("Background music path (optional): "))

    return args


def normalize_whitespace(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def get_render_spec(resolution: str) -> RenderSpec:
    if resolution == "vertical-4k":
        return RenderSpec(width=2160, height=3840, fps=DEFAULT_FPS, label="4K vertical")
    if resolution == "landscape":
        return RenderSpec(width=1920, height=1080, fps=DEFAULT_FPS, label="HD landscape")
    if resolution == "landscape-4k":
        return RenderSpec(width=3840, height=2160, fps=DEFAULT_FPS, label="4K landscape")
    return RenderSpec(width=1080, height=1920, fps=DEFAULT_FPS, label="HD vertical")


def scene_text_to_prompt(scene_text: str) -> str:
    cleaned = normalize_whitespace(scene_text)
    if cleaned:
        return cleaned
    return "dynamic action moment"


def build_scene_prompt_request(scene_text: str, title: str, photorealistic: bool) -> str:
    realism = "photorealistic cinematic still frame" if photorealistic else "cinematic stylized frame"
    return textwrap.dedent(
        f"""
        Convert this Vietnamese narration into one short English image prompt.

        Video title: {title}
        Narration: {scene_text}

        Rules:
        - Preserve the exact action, subject, location, and time of day.
        - Do not invent extra people, monsters, fantasy, or unrelated objects.
        - Output one line only, in English.
        - Make it suitable for {realism} generation.
        - Keep it under 45 words.
        """
    ).strip()


def parse_hashtags(value: str) -> list[str]:
    hashtags = []
    for raw_tag in value.split():
        cleaned = raw_tag.strip()
        if not cleaned:
            continue
        if not cleaned.startswith("#"):
            cleaned = f"#{cleaned}"
        hashtags.append(cleaned)
    return hashtags


def infer_title_from_script(script: str) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", script)
    first_sentence = normalize_whitespace(sentences[0] if sentences else script)
    title = first_sentence[:70].strip(" .,!?:;-")
    return title or "Video ngan"


def require_text(args: argparse.Namespace) -> str:
    if args.text:
        return normalize_whitespace(args.text)
    if args.text_file:
        return normalize_whitespace(Path(args.text_file).read_text(encoding="utf-8"))
    raise ValueError("Provide either --text or --text-file.")


def get_ai_model(provider: str, override: str) -> str:
    if override:
        return override
    if provider == "gemini":
        return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    if provider == "openrouter":
        return os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)
    if provider == "huggingface":
        return os.getenv("HUGGINGFACE_TEXT_MODEL", DEFAULT_HUGGINGFACE_TEXT_MODEL)
    if provider == "ollama":
        return os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
    return os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)


def extract_json_object(payload: str) -> dict:
    cleaned = payload.strip()
    cleaned = cleaned.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1:
        raise RuntimeError("AI response did not contain a JSON object.")
    return json.loads(cleaned[start : end + 1])


def build_ai_prompt(topic: str, duration_seconds: int) -> str:
    target_words = max(70, min(220, int(duration_seconds * 2.5)))
    return textwrap.dedent(
        f"""
        You are writing a short-form social video package in Vietnamese.
        Topic: {topic}
        Target duration: about {duration_seconds} seconds.
        Target script length: around {target_words} words.

        Return valid JSON only with this shape:
        {{
          "title": "...",
          "description": "...",
          "hashtags": ["#shorts", "#tiktok", "#..."],
          "script": "..."
        }}

        Requirements:
        - Strong hook in the first sentence.
        - Clear and conversational Vietnamese.
        - No markdown.
        - Hashtags array should contain 4 to 7 items.
        - Script should be suitable for TTS narration.
        """
    ).strip()


def provider_has_key(provider: str) -> bool:
    if provider == "gemini":
        return bool(normalize_whitespace(os.getenv("GEMINI_API_KEY")))
    if provider == "openrouter":
        return bool(normalize_whitespace(os.getenv("OPENROUTER_API_KEY")))
    if provider == "huggingface":
        return bool(normalize_whitespace(os.getenv("HUGGINGFACE_API_KEY") or os.getenv("HF_TOKEN")))
    if provider == "ollama":
        return True
    return bool(normalize_whitespace(os.getenv("OPENAI_API_KEY")))


def show_warning_dialog(title: str, message: str) -> None:
    if os.getenv("VIDEO_BOT_DISABLE_DIALOGS", "false").lower() == "true":
        print(f"{title}: {message}")
        return

    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        messagebox.showwarning(title, message, parent=root)
        root.destroy()
    except Exception:
        print(f"{title}: {message}")


def notify_missing_ai_keys(missing_providers: list[str], fallback_reason: str) -> None:
    provider_labels = {
        "openai": "OPENAI_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
        "huggingface": "HUGGINGFACE_API_KEY or HF_TOKEN",
    }
    missing_labels = [provider_labels.get(provider, provider) for provider in missing_providers]
    message = (
        "Bot khong tim thay khoa AI de sinh kich ban tu chu de.\n\n"
        f"Thieu: {', '.join(missing_labels)}\n\n"
        "Bot se chuyen sang kich ban mau noi bo de tiep tuc tao video.\n"
        "Neu muon dung AI that, hay them khoa vao file .env roi chay lai.\n\n"
        f"Chi tiet: {fallback_reason}"
    )
    show_warning_dialog("Thieu khoa AI", message)


def build_local_script_bundle(topic: str, duration_seconds: int) -> ScriptBundle:
    target_points = max(3, min(6, round(duration_seconds / 10)))
    bullet_lines = []
    for index in range(1, target_points + 1):
        bullet_lines.append(
            f"Y {index} ve {topic} la mot diem quan trong ma nguoi xem co the ap dung ngay trong thuc te."
        )

    script = " ".join(
        [
            f"Neu ban dang quan tam den {topic}, day la ban tom tat nhanh de bat dau dung huong.",
            *bullet_lines,
            f"Tom lai, {topic} se de hieu hon neu ban bat dau tu nhung buoc nho va lam deu dan moi ngay.",
        ]
    )
    hashtags = ["#shorts", "#tiktok", "#youtube", f"#{re.sub(r'[^a-zA-Z0-9]+', '', topic)[:18] or 'video'}"]
    return ScriptBundle(
        title=topic.title()[:80],
        description=f"Video ngan ve chu de: {topic}",
        hashtags=hashtags,
        script=normalize_whitespace(script),
    )


def build_provider_attempts(provider: str, model: str) -> list[tuple[str, str]]:
    if provider == "auto":
        provider_order = ["openai", "gemini", "openrouter", "huggingface", "ollama"]
    else:
        provider_order = [provider, "openrouter", "huggingface", "ollama", "gemini", "openai"]

    attempts: list[tuple[str, str]] = []
    seen = set()
    for provider_name in provider_order:
        if provider_name in seen:
            continue
        seen.add(provider_name)
        attempts.append((provider_name, model if provider_name == provider else get_ai_model(provider_name, "")))
    return attempts


def generate_script_with_fallback(topic: str, provider: str, model: str, duration_seconds: int) -> ScriptBundle:
    attempts = build_provider_attempts(provider, model)
    attempted_errors = []
    missing_providers = []

    for current_provider, current_model in attempts:
        if not provider_has_key(current_provider):
            attempted_errors.append(f"{current_provider}: missing API key")
            missing_providers.append(current_provider)
            continue
        try:
            print(f"Generating script with {current_provider}:{current_model}...")
            if current_provider == "openai":
                return generate_with_openai(topic, current_model, duration_seconds)
            if current_provider == "openrouter":
                return generate_with_openrouter(topic, current_model, duration_seconds)
            if current_provider == "huggingface":
                return generate_with_huggingface(topic, current_model, duration_seconds)
            if current_provider == "ollama":
                return generate_with_ollama(topic, current_model, duration_seconds)
            return generate_with_gemini(topic, current_model, duration_seconds)
        except Exception as exc:
            attempted_errors.append(f"{current_provider}: {exc}")

    details = " | ".join(attempted_errors)
    if missing_providers:
        notify_missing_ai_keys(missing_providers, details)
    print(
        "AI script generation unavailable. Falling back to a local template script. "
        f"Details: {details}"
    )
    return build_local_script_bundle(topic, duration_seconds)


def generate_with_openai(topic: str, model: str, duration_seconds: int) -> ScriptBundle:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY to use OpenAI script generation.")

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "Return only valid JSON."},
                {"role": "user", "content": build_ai_prompt(topic, duration_seconds)},
            ],
            "temperature": 0.9,
        },
        timeout=90,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    data = extract_json_object(content)
    return ScriptBundle(
        title=normalize_whitespace(data.get("title")),
        description=normalize_whitespace(data.get("description")),
        hashtags=[tag for tag in data.get("hashtags", []) if isinstance(tag, str)],
        script=normalize_whitespace(data.get("script")),
    )


def generate_with_gemini(topic: str, model: str, duration_seconds: int) -> ScriptBundle:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY to use Gemini script generation.")

    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
        headers={"Content-Type": "application/json"},
        json={
            "contents": [
                {
                    "parts": [
                        {"text": build_ai_prompt(topic, duration_seconds)}
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json"
            },
        },
        timeout=90,
    )
    response.raise_for_status()
    content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    data = extract_json_object(content)
    return ScriptBundle(
        title=normalize_whitespace(data.get("title")),
        description=normalize_whitespace(data.get("description")),
        hashtags=[tag for tag in data.get("hashtags", []) if isinstance(tag, str)],
        script=normalize_whitespace(data.get("script")),
    )


def generate_with_openrouter(topic: str, model: str, duration_seconds: int) -> ScriptBundle:
    api_key = normalize_whitespace(os.getenv("OPENROUTER_API_KEY"))
    if not api_key:
        raise RuntimeError("Set OPENROUTER_API_KEY to use OpenRouter script generation.")

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://localhost",
            "X-Title": "social-video-bot",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": "Return only valid JSON."},
                {"role": "user", "content": build_ai_prompt(topic, duration_seconds)},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.9,
        },
        timeout=90,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    data = extract_json_object(content)
    return ScriptBundle(
        title=normalize_whitespace(data.get("title")),
        description=normalize_whitespace(data.get("description")),
        hashtags=[tag for tag in data.get("hashtags", []) if isinstance(tag, str)],
        script=normalize_whitespace(data.get("script")),
    )


def huggingface_headers() -> dict[str, str]:
    token = normalize_whitespace(os.getenv("HUGGINGFACE_API_KEY") or os.getenv("HF_TOKEN"))
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def generate_with_huggingface(topic: str, model: str, duration_seconds: int) -> ScriptBundle:
    response = requests.post(
        f"https://api-inference.huggingface.co/models/{model}",
        headers=huggingface_headers(),
        json={
            "inputs": build_ai_prompt(topic, duration_seconds),
            "parameters": {
                "return_full_text": False,
                "max_new_tokens": 700,
                "temperature": 0.8,
            },
        },
        timeout=120,
    )
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        raise RuntimeError(payload["error"])
    if isinstance(payload, list) and payload:
        content = payload[0].get("generated_text", "")
    elif isinstance(payload, dict):
        content = payload.get("generated_text", "")
    else:
        raise RuntimeError("Unexpected Hugging Face response format.")

    data = extract_json_object(content)
    return ScriptBundle(
        title=normalize_whitespace(data.get("title")),
        description=normalize_whitespace(data.get("description")),
        hashtags=[tag for tag in data.get("hashtags", []) if isinstance(tag, str)],
        script=normalize_whitespace(data.get("script")),
    )


def generate_with_ollama(topic: str, model: str, duration_seconds: int) -> ScriptBundle:
    endpoint = normalize_whitespace(os.getenv("OLLAMA_ENDPOINT")) or "http://127.0.0.1:11434/api/generate"
    response = requests.post(
        endpoint,
        json={
            "model": model,
            "prompt": build_ai_prompt(topic, duration_seconds),
            "stream": False,
        },
        timeout=120,
    )
    response.raise_for_status()
    payload = response.json()
    content = payload.get("response", "")
    data = extract_json_object(content)
    return ScriptBundle(
        title=normalize_whitespace(data.get("title")),
        description=normalize_whitespace(data.get("description")),
        hashtags=[tag for tag in data.get("hashtags", []) if isinstance(tag, str)],
        script=normalize_whitespace(data.get("script")),
    )


def complete_text_with_openai(prompt: str, model: str) -> str:
    api_key = normalize_whitespace(os.getenv("OPENAI_API_KEY"))
    if not api_key:
        raise RuntimeError("Missing OPENAI_API_KEY")
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        },
        timeout=90,
    )
    response.raise_for_status()
    return normalize_whitespace(response.json()["choices"][0]["message"]["content"])


def complete_text_with_gemini(prompt: str, model: str) -> str:
    api_key = normalize_whitespace(os.getenv("GEMINI_API_KEY"))
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
        headers={"Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=90,
    )
    response.raise_for_status()
    return normalize_whitespace(response.json()["candidates"][0]["content"]["parts"][0]["text"])


def complete_text_with_openrouter(prompt: str, model: str) -> str:
    api_key = normalize_whitespace(os.getenv("OPENROUTER_API_KEY"))
    if not api_key:
        raise RuntimeError("Missing OPENROUTER_API_KEY")
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://localhost",
            "X-Title": "social-video-bot",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        },
        timeout=90,
    )
    response.raise_for_status()
    return normalize_whitespace(response.json()["choices"][0]["message"]["content"])


def complete_text_with_huggingface(prompt: str, model: str) -> str:
    response = requests.post(
        f"https://api-inference.huggingface.co/models/{model}",
        headers=huggingface_headers(),
        json={
            "inputs": prompt,
            "parameters": {"return_full_text": False, "max_new_tokens": 180, "temperature": 0.3},
        },
        timeout=120,
    )
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        raise RuntimeError(payload["error"])
    if isinstance(payload, list) and payload:
        return normalize_whitespace(payload[0].get("generated_text", ""))
    if isinstance(payload, dict):
        return normalize_whitespace(payload.get("generated_text", ""))
    raise RuntimeError("Unexpected Hugging Face response format.")


def complete_text_with_ollama(prompt: str, model: str) -> str:
    endpoint = normalize_whitespace(os.getenv("OLLAMA_ENDPOINT")) or "http://127.0.0.1:11434/api/generate"
    response = requests.post(
        endpoint,
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=120,
    )
    response.raise_for_status()
    return normalize_whitespace(response.json().get("response", ""))


def complete_text_with_provider(prompt: str, provider: str, model: str) -> str:
    if provider == "openai":
        return complete_text_with_openai(prompt, model)
    if provider == "gemini":
        return complete_text_with_gemini(prompt, model)
    if provider == "openrouter":
        return complete_text_with_openrouter(prompt, model)
    if provider == "huggingface":
        return complete_text_with_huggingface(prompt, model)
    if provider == "ollama":
        return complete_text_with_ollama(prompt, model)
    raise RuntimeError(f"Unsupported provider: {provider}")


def make_local_scene_prompt(scene_text: str, photorealistic: bool) -> str:
    base = scene_text_to_prompt(scene_text)
    prefix = "photorealistic cinematic action still," if photorealistic else "cinematic scene,"
    return normalize_whitespace(
        f"{prefix} exact scene: {base}. Preserve the same subject, same action, same setting, realistic composition, no text, no watermark"
    )


def build_scene_plans(bundle: ScriptBundle, provider: str, model: str, photorealistic: bool) -> list[ScenePlan]:
    narration_parts = split_script(bundle.script, max_chars=BODY_MAX_CHARS)
    plans: list[ScenePlan] = []
    provider_attempts = build_provider_attempts(provider, model)

    for narration in narration_parts:
        visual_prompt = ""
        request_prompt = build_scene_prompt_request(narration, bundle.title, photorealistic)
        for current_provider, current_model in provider_attempts:
            if not provider_has_key(current_provider):
                continue
            try:
                visual_prompt = complete_text_with_provider(request_prompt, current_provider, current_model)
                if visual_prompt:
                    break
            except Exception:
                continue
        if not visual_prompt:
            visual_prompt = make_local_scene_prompt(narration, photorealistic)
        plans.append(ScenePlan(narration=narration, visual_prompt=visual_prompt))

    return plans


def build_visual_prompt(bundle: ScriptBundle, style: str) -> str:
    story_seed = normalize_whitespace(bundle.script[:240])
    return normalize_whitespace(
        f"Vertical cinematic background for a short social video about {bundle.title}. {bundle.description}. "
        f"Mood and visual cues: {style}. "
        f"Use clean composition, rich lighting, premium color grading, no text, no watermark. "
        f"Story context: {story_seed}"
    )


def build_scene_visual_prompt(
    bundle: ScriptBundle,
    scene_prompt_text: str,
    style: str,
    photorealistic: bool,
    render_spec: RenderSpec,
) -> str:
    realism = (
        "photorealistic, ultra detailed, cinematic action photography, realistic skin, realistic lighting, natural motion blur,"
        if photorealistic
        else "stylized cinematic, detailed, dynamic composition,"
    )
    orientation = "vertical frame" if render_spec.height > render_spec.width else "landscape frame"
    return normalize_whitespace(
        f"{realism} {orientation}, scene from a short video titled {bundle.title}. "
        f"Action description: {scene_text_to_prompt(scene_prompt_text)}. "
        f"Visual style: {style}. "
        "strictly follow the described action and setting, keep the same subject, single coherent moment, strong subject focus, dramatic camera angle, high detail, no text, no watermark"
    )


def generate_background_with_pollinations(prompt: str, output_path: Path, render_spec: RenderSpec) -> Path:
    model = normalize_whitespace(os.getenv("POLLINATIONS_IMAGE_MODEL")) or DEFAULT_POLLINATIONS_IMAGE_MODEL
    url = (
        f"https://image.pollinations.ai/prompt/{quote(prompt)}"
        f"?width={render_spec.width}&height={render_spec.height}&model={model}&nologo=true&enhance=true"
    )
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    output_path.write_bytes(response.content)
    return output_path


def generate_background_with_huggingface(prompt: str, output_path: Path) -> Path:
    model = normalize_whitespace(os.getenv("HUGGINGFACE_IMAGE_MODEL")) or DEFAULT_HUGGINGFACE_IMAGE_MODEL
    response = requests.post(
        f"https://api-inference.huggingface.co/models/{model}",
        headers=huggingface_headers(),
        json={"inputs": prompt},
        timeout=180,
    )
    response.raise_for_status()
    output_path.write_bytes(response.content)
    return output_path


def generate_ai_background_image(
    bundle: ScriptBundle,
    output_path: Path,
    provider: str,
    style: str,
    render_spec: RenderSpec,
) -> Path | None:
    prompt = build_visual_prompt(bundle, style)
    if provider == "none":
        return None

    provider_order = ["pollinations", "huggingface"] if provider == "auto" else [provider]
    errors = []
    for provider_name in provider_order:
        try:
            print(f"Generating background with {provider_name}...")
            if provider_name == "pollinations":
                return generate_background_with_pollinations(prompt, output_path, render_spec)
            if provider_name == "huggingface":
                return generate_background_with_huggingface(prompt, output_path)
        except Exception as exc:
            errors.append(f"{provider_name}: {exc}")

    print(f"AI background generation skipped. Details: {' | '.join(errors)}")
    return None


def generate_scene_background_images(
    bundle: ScriptBundle,
    scene_plans: list[ScenePlan],
    temp_root: Path,
    provider: str,
    style: str,
    photorealistic: bool,
    render_spec: RenderSpec,
) -> list[Path | None]:
    if provider == "none":
        return [None for _ in scene_plans]

    generated_paths: list[Path | None] = []
    for index, scene_plan in enumerate(scene_plans, start=1):
        scene_prompt = build_scene_visual_prompt(
            bundle=bundle,
            scene_prompt_text=scene_plan.visual_prompt,
            style=style,
            photorealistic=photorealistic,
            render_spec=render_spec,
        )
        scene_output = temp_root / f"scene_visual_{index}.png"
        provider_order = ["pollinations", "huggingface"] if provider == "auto" else [provider]
        generated_path = None
        errors = []
        for provider_name in provider_order:
            try:
                print(f"Generating scene {index} with {provider_name}...")
                if provider_name == "pollinations":
                    generated_path = generate_background_with_pollinations(scene_prompt, scene_output, render_spec)
                elif provider_name == "huggingface":
                    generated_path = generate_background_with_huggingface(scene_prompt, scene_output)
                if generated_path is not None:
                    break
            except Exception as exc:
                errors.append(f"{provider_name}: {exc}")
        if generated_path is None and errors:
            print(f"Scene {index} AI image skipped. Details: {' | '.join(errors)}")
        generated_paths.append(generated_path)

    return generated_paths


def build_script_bundle(args: argparse.Namespace) -> ScriptBundle:
    if args.generate_script or args.topic:
        provider = args.ai_provider
        model = get_ai_model(provider, args.ai_model)
        topic = normalize_whitespace(args.topic or args.text)
        if not topic:
            raise RuntimeError("Provide --topic when using --generate-script.")

        bundle = generate_script_with_fallback(topic, provider, model, args.duration_seconds)

        if args.title:
            bundle.title = args.title
        if args.description:
            bundle.description = args.description
        if args.hashtags:
            bundle.hashtags = parse_hashtags(args.hashtags)

        bundle.title = bundle.title or infer_title_from_script(bundle.script)
        bundle.hashtags = bundle.hashtags or ["#shorts", "#tiktok", "#youtube"]
        return bundle

    script = require_text(args)
    return ScriptBundle(
        title=args.title or infer_title_from_script(script),
        description=args.description,
        hashtags=parse_hashtags(args.hashtags),
        script=script,
    )


def split_script(script: str, max_chars: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", script)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(sentence) > max_chars:
            words = sentence.split()
            partial = ""
            for word in words:
                candidate = f"{partial} {word}".strip()
                if len(candidate) <= max_chars:
                    partial = candidate
                else:
                    if partial:
                        chunks.append(partial)
                    partial = word
            if partial:
                if current:
                    chunks.append(current)
                    current = ""
                chunks.append(partial)
            continue

        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = sentence

    if current:
        chunks.append(current)

    if not chunks:
        raise ValueError("No usable text was found in the script.")

    return chunks


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = []
    if bold:
        candidates.extend(["arialbd.ttf", "seguisb.ttf", "DejaVuSans-Bold.ttf"])
    else:
        candidates.extend(["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"])

    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def default_chrome_profile_dir() -> str:
    candidate = Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "User Data"
    return str(candidate) if candidate.exists() else ""


def resolve_optional_path(value: str) -> Path | None:
    cleaned = normalize_whitespace(value)
    if not cleaned:
        return None
    path = Path(cleaned)
    return path if path.exists() else None


def copy_profile_directory(source: Path, destination: Path) -> None:
    skip_dir_names = {
        "Cache",
        "Code Cache",
        "DawnCache",
        "GPUCache",
        "GrShaderCache",
        "ShaderCache",
        "Media Cache",
        "Safe Browsing Network",
        "Service Worker",
        "Session Storage",
        "Sessions",
        "blob_storage",
    }
    skip_file_suffixes = {".log", ".tmp"}

    for root, _, files in os.walk(source):
        root_path = Path(root)
        if any(part in skip_dir_names for part in root_path.parts):
            continue
        relative_root = root_path.relative_to(source)
        target_root = destination / relative_root
        target_root.mkdir(parents=True, exist_ok=True)
        for file_name in files:
            if any(file_name.endswith(suffix) for suffix in skip_file_suffixes):
                continue
            source_file = root_path / file_name
            target_file = target_root / file_name
            try:
                shutil.copy2(source_file, target_file)
            except OSError:
                continue


def build_background(background_image: Path | None, render_spec: RenderSpec) -> Image.Image:
    width = render_spec.width
    height = render_spec.height
    if background_image and background_image.exists():
        base = Image.open(background_image).convert("RGB")
        base = ImageOps.fit(base, (width, height), method=Image.Resampling.LANCZOS)
        base = base.filter(ImageFilter.GaussianBlur(radius=1.4))
    else:
        base = Image.new("RGB", (width, height), "#08111f")
        draw = ImageDraw.Draw(base)
        for y in range(height):
            ratio = y / height
            red = int(8 + (22 - 8) * ratio)
            green = int(17 + (82 - 17) * ratio)
            blue = int(31 + (120 - 31) * ratio)
            draw.line((0, y, width, y), fill=(red, green, blue))
        draw.ellipse((int(width * 0.06), int(height * 0.08), int(width * 0.52), int(height * 0.34)), fill="#0f4c81")
        draw.ellipse((int(width * 0.58), int(height * 0.56), int(width * 1.05), int(height * 0.83)), fill="#1c6aa4")
        draw.ellipse((int(width * 0.7), int(height * 0.09), int(width * 1.02), int(height * 0.27)), fill="#4ca0c8")

    overlay = Image.new("RGBA", (width, height), (5, 10, 20, 120))
    combined = Image.alpha_composite(base.convert("RGBA"), overlay)

    accent = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    accent_draw = ImageDraw.Draw(accent)
    accent_draw.rounded_rectangle((int(width * 0.045), int(height * 0.03), width - int(width * 0.045), height - int(height * 0.03)), radius=max(30, int(width * 0.03)), outline=(255, 255, 255, 30), width=2)
    accent_draw.rounded_rectangle((int(width * 0.052), int(height * 0.036), width - int(width * 0.052), height - int(height * 0.036)), radius=max(28, int(width * 0.028)), outline=(116, 212, 255, 24), width=2)
    return Image.alpha_composite(combined, accent).convert("RGBA")


def render_text_card(base_image: Image.Image, bundle: ScriptBundle, body: str, slide_number: int, total_slides: int, render_spec: RenderSpec, minimal_overlay: bool = False) -> Image.Image:
    image = base_image.copy()
    draw = ImageDraw.Draw(image)
    width = render_spec.width
    height = render_spec.height

    if minimal_overlay:
        title_font = load_font(max(54, width // 20), bold=True)
        meta_font = load_font(max(28, width // 36), bold=True)
        gradient = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        gradient_draw = ImageDraw.Draw(gradient)
        gradient_draw.rectangle((0, int(height * 0.68), width, height), fill=(6, 10, 18, 145))
        image = Image.alpha_composite(image.convert("RGBA"), gradient).convert("RGBA")
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((int(width * 0.05), int(height * 0.05), int(width * 0.32), int(height * 0.1)), radius=max(20, width // 40), fill=(12, 19, 34, 220))
        draw.text((int(width * 0.08), int(height * 0.064)), bundle.title[:36], font=title_font, fill="#f8fafc")
        draw.text((int(width * 0.06), int(height * 0.91)), f"Scene {slide_number}/{total_slides}", font=meta_font, fill="#dbeafe")
        return image

    title_font = load_font(max(64, width // 16), bold=True)
    body_font = load_font(max(42, width // 20))
    meta_font = load_font(max(28, width // 36), bold=True)
    chip_font = load_font(max(26, width // 38), bold=True)

    draw.rounded_rectangle((int(width * 0.067), int(height * 0.045), int(width * 0.296), int(height * 0.078)), radius=max(18, width // 44), fill=(12, 19, 34, 220))
    draw.text((int(width * 0.096), int(height * 0.053)), "AI VIDEO BOT", font=chip_font, fill="#ecfeff")

    draw.rounded_rectangle((int(width * 0.067), int(height * 0.11), width - int(width * 0.067), int(height * 0.266)), radius=max(28, width // 30), fill=(9, 14, 28, 218))
    draw.rounded_rectangle((int(width * 0.067), int(height * 0.297), width - int(width * 0.067), int(height * 0.693)), radius=max(38, width // 24), fill=(244, 248, 255, 233))

    title_text = textwrap.fill(bundle.title[:82], width=18)
    body_text = textwrap.fill(body, width=24)

    draw.multiline_text((int(width * 0.109), int(height * 0.136)), title_text, font=title_font, fill="#f8fafc", spacing=12)
    draw.multiline_text((int(width * 0.111), int(height * 0.343)), body_text, font=body_font, fill="#111827", spacing=18)

    progress_width = int(((width - int(width * 0.148)) * slide_number) / max(total_slides, 1))
    left = int(width * 0.074)
    draw.rounded_rectangle((left, int(height * 0.744), width - left, int(height * 0.758)), radius=12, fill=(255, 255, 255, 50))
    draw.rounded_rectangle((left, int(height * 0.744), left + progress_width, int(height * 0.758)), radius=12, fill="#67e8f9")
    draw.text((int(width * 0.078), int(height * 0.773)), f"Scene {slide_number}/{total_slides}", font=meta_font, fill="#dbeafe")

    if bundle.hashtags:
        draw.text((int(width * 0.078), int(height * 0.798)), " ".join(bundle.hashtags[:4]), font=meta_font, fill="#a5f3fc")

    return image


def render_subtitle_overlay(text: str, output_path: Path, render_spec: RenderSpec) -> None:
    width = render_spec.width
    height = render_spec.height
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    subtitle_font = load_font(max(44, width // 24), bold=True)
    wrapped_text = textwrap.fill(text, width=26)

    box_top = int(height * 0.82)
    box_bottom = int(height * 0.95)
    horizontal = int(width * 0.052)
    draw.rounded_rectangle((horizontal, box_top, width - horizontal, box_bottom), radius=max(28, width // 30), fill=(4, 8, 18, 190))
    draw.multiline_text(
        (int(width * 0.093), box_top + int(height * 0.0125)),
        wrapped_text,
        font=subtitle_font,
        fill="#ffffff",
        spacing=14,
        stroke_width=2,
        stroke_fill="#020617",
    )
    canvas.save(output_path)


async def synthesize_speech(text: str, voice: str, output_path: Path) -> None:
    communicate = edge_tts.Communicate(text, voice=voice)
    await communicate.save(str(output_path))


def generate_tts_audio(text: str, voice: str, output_path: Path, attempts: int = 3) -> None:
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            asyncio.run(synthesize_speech(text, voice=voice, output_path=output_path))
            return
        except Exception as exc:
            last_error = exc
            if output_path.exists():
                try:
                    output_path.unlink()
                except OSError:
                    pass
            if attempt < attempts:
                time.sleep(2)
    raise RuntimeError(f"Text-to-speech failed after {attempts} attempts: {last_error}")


def apply_background_music(video_clip: CompositeVideoClip, music_path: Path | None, volume: float) -> CompositeVideoClip:
    if not music_path or not music_path.exists():
        return video_clip

    source_music = AudioFileClip(str(music_path))
    effect_music = source_music
    try:
        if effect_music.duration < video_clip.duration:
            effect_music = effect_music.with_effects([afx.AudioLoop(duration=video_clip.duration)])
        effect_music = effect_music.subclipped(0, video_clip.duration).with_volume_scaled(volume)
        if video_clip.audio is not None:
            mixed_audio = CompositeAudioClip([video_clip.audio, effect_music])
        else:
            mixed_audio = effect_music
        return video_clip.with_audio(mixed_audio)
    finally:
        source_music.close()


def validate_rendered_video(video_path: Path) -> None:
    clip = None
    try:
        clip = VideoFileClip(str(video_path))
        _ = clip.duration
        _ = clip.size
    finally:
        if clip is not None:
            clip.close()


def build_video(
    bundle: ScriptBundle,
    output_path: Path,
    voice: str,
    background_image_path: Path | None,
    background_music_path: Path | None,
    music_volume: float,
    subtitles_enabled: bool,
    render_spec: RenderSpec,
    scene_visuals: bool,
    visual_provider: str,
    background_style: str,
    photorealistic: bool,
    scene_prompt_provider: str,
    scene_prompt_model: str,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scene_plans = build_scene_plans(
        bundle,
        provider=scene_prompt_provider,
        model=scene_prompt_model,
        photorealistic=photorealistic,
    )
    clips = []
    temp_output_path = output_path.with_name(f"{output_path.stem}.rendering{output_path.suffix}")

    temp_root = Path(tempfile.mkdtemp(prefix="social-video-bot-"))
    final_clip = None
    try:
        if temp_output_path.exists():
            temp_output_path.unlink()
        base_background = build_background(background_image_path, render_spec)
        scene_backgrounds = (
            generate_scene_background_images(
                bundle=bundle,
                scene_plans=scene_plans,
                temp_root=temp_root,
                provider=visual_provider,
                style=background_style,
                photorealistic=photorealistic,
                render_spec=render_spec,
            )
            if scene_visuals
            else [None] * len(scene_plans)
        )

        for index, scene_plan in enumerate(scene_plans, start=1):
            slide_image_path = temp_root / f"slide_{index}.png"
            subtitle_path = temp_root / f"subtitle_{index}.png"
            audio_path = temp_root / f"audio_{index}.mp3"

            scene_background_path = scene_backgrounds[index - 1] if index - 1 < len(scene_backgrounds) else None
            scene_background = build_background(scene_background_path or background_image_path, render_spec)
            slide_image = render_text_card(
                scene_background if scene_visuals else base_background,
                bundle,
                scene_plan.narration,
                index,
                len(scene_plans),
                render_spec,
                minimal_overlay=scene_visuals,
            )
            slide_image.save(slide_image_path)

            generate_tts_audio(scene_plan.narration, voice=voice, output_path=audio_path)
            audio_clip = AudioFileClip(str(audio_path))

            base_clip = ImageClip(str(slide_image_path)).with_duration(audio_clip.duration)
            layers = [base_clip]
            if subtitles_enabled:
                render_subtitle_overlay(scene_plan.narration, subtitle_path, render_spec)
                layers.append(ImageClip(str(subtitle_path)).with_duration(audio_clip.duration))

            composed_clip = CompositeVideoClip(layers, size=(render_spec.width, render_spec.height)).with_audio(audio_clip)
            clips.append(composed_clip)

        final_clip = concatenate_videoclips(clips, method="compose")
        final_clip = apply_background_music(final_clip, background_music_path, music_volume)
        final_clip.write_videofile(
            str(temp_output_path),
            fps=render_spec.fps,
            codec="libx264",
            audio_codec="aac",
            threads=4,
        )
        validate_rendered_video(temp_output_path)
        if output_path.exists():
            output_path.unlink()
        shutil.move(str(temp_output_path), str(output_path))
    finally:
        if final_clip is not None:
            try:
                final_clip.close()
            except Exception:
                pass
        for clip in clips:
            try:
                if getattr(clip, "audio", None) is not None:
                    clip.audio.close()
            except Exception:
                pass
            try:
                clip.close()
            except Exception:
                pass
        if temp_output_path.exists():
            try:
                temp_output_path.unlink()
            except OSError:
                pass
        shutil.rmtree(temp_root, ignore_errors=True)

    return output_path


def find_youtube_client_secret_path() -> Path:
    env_path = normalize_whitespace(os.getenv("YOUTUBE_CLIENT_SECRETS_FILE"))
    candidates = []
    if env_path:
        candidates.append(Path(env_path))

    downloads_dir = Path.home() / "Downloads"
    candidates.extend(
        [
            Path("client_secret.json"),
            Path("client_secrets.json"),
            Path("youtube_client_secret.json"),
            downloads_dir / "client_secret.json",
            downloads_dir / "client_secrets.json",
        ]
    )
    if downloads_dir.exists():
        candidates.extend(downloads_dir.glob("client_secret*.json"))
        candidates.extend(downloads_dir.glob("*apps.googleusercontent.com*.json"))

    for candidate in candidates:
        if candidate.exists():
            return candidate

    raise RuntimeError(
        "No YouTube OAuth client secret file was found. Put client_secret.json in this folder or set YOUTUBE_CLIENT_SECRETS_FILE."
    )


def authenticate_youtube() -> tuple[object, Path]:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    client_secret_path = find_youtube_client_secret_path()
    token_path = Path(os.getenv("YOUTUBE_TOKEN_FILE", "youtube_token.json"))

    credentials = None
    if token_path.exists():
        credentials = Credentials.from_authorized_user_file(str(token_path), YOUTUBE_SCOPES)

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    elif not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_path), YOUTUBE_SCOPES)
        credentials = flow.run_local_server(port=0)
        token_path.write_text(credentials.to_json(), encoding="utf-8")

    return credentials, token_path


def setup_youtube_auth() -> bool:
    try:
        _, token_path = authenticate_youtube()
        print(f"YouTube OAuth ready. Token saved to: {token_path}")
        return True
    except RuntimeError as exc:
        show_warning_dialog(
            "Thieu file YouTube OAuth",
            "Khong tim thay file client_secret.json de dang nhap YouTube.\n\n"
            "Cach sua:\n"
            "1. Tai file OAuth Desktop App tu Google Cloud Console.\n"
            "2. Dat file vao cung thu muc voi social_video_bot.py hoac cap nhat YOUTUBE_CLIENT_SECRETS_FILE trong .env.\n"
            "3. Chay lai lenh --youtube-auth-only.\n\n"
            f"Chi tiet: {exc}",
        )
        print(f"YouTube auth skipped: {exc}")
        return False


def upload_to_youtube(video_path: Path, bundle: ScriptBundle, privacy: str) -> None:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    credentials, token_path = authenticate_youtube()
    youtube = build("youtube", "v3", credentials=credentials)
    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": bundle.title,
                "description": f"{bundle.description}\n\n{' '.join(bundle.hashtags)}".strip(),
                "tags": [tag.lstrip("#") for tag in bundle.hashtags],
                "categoryId": "22",
            },
            "status": {"privacyStatus": privacy},
        },
        media_body=MediaFileUpload(str(video_path), chunksize=-1, resumable=True),
    )

    response = None
    while response is None:
        _, response = request.next_chunk()

    print(f"YouTube upload complete: {response.get('id')} (token: {token_path})")


def try_upload_to_youtube(video_path: Path, bundle: ScriptBundle, privacy: str) -> bool:
    try:
        upload_to_youtube(video_path=video_path, bundle=bundle, privacy=privacy)
        return True
    except RuntimeError as exc:
        show_warning_dialog(
            "Bo qua upload YouTube",
            "Bot khong the upload len YouTube vi thieu file OAuth client secret.\n\n"
            "Hay dat client_secret.json canh file social_video_bot.py hoac sua bien YOUTUBE_CLIENT_SECRETS_FILE trong .env.\n"
            "Video da tao van duoc giu nguyen trong thu muc output.\n\n"
            f"Chi tiet: {exc}",
        )
        print(f"Skipping YouTube upload: {exc}")
        return False


def wait_for_first(driver, locators: list[tuple[str, str]], timeout_seconds: int, clickable: bool = False):
    from selenium.webdriver.common.by import By

    strategy_map = {
        "css": By.CSS_SELECTOR,
        "xpath": By.XPATH,
    }
    end_time = time.time() + timeout_seconds
    last_error = None

    while time.time() < end_time:
        for strategy, selector in locators:
            by = strategy_map[strategy]
            elements = driver.find_elements(by, selector)
            for element in elements:
                try:
                    if not element.is_displayed():
                        continue
                    if clickable and not element.is_enabled():
                        continue
                    return element, selector
                except Exception as exc:
                    last_error = exc
        time.sleep(1)

    raise RuntimeError(f"Could not locate element from selectors: {locators}. Last error: {last_error}")


def tiktok_selectors() -> dict[str, list[tuple[str, str]]]:
    upload_css = normalize_whitespace(os.getenv("TIKTOK_UPLOAD_INPUT_CSS"))
    caption_css = normalize_whitespace(os.getenv("TIKTOK_CAPTION_CSS"))
    caption_xpath = normalize_whitespace(os.getenv("TIKTOK_CAPTION_XPATH"))
    post_xpath = normalize_whitespace(os.getenv("TIKTOK_POST_BUTTON_XPATH"))

    upload_locators = [("css", upload_css)] if upload_css else []
    upload_locators.extend(
        [
            ("css", "input[type='file']"),
            ("css", "input[accept*='video']"),
            ("css", "input[data-e2e='upload-input']"),
        ]
    )

    caption_locators = []
    if caption_css:
        caption_locators.append(("css", caption_css))
    if caption_xpath:
        caption_locators.append(("xpath", caption_xpath))
    caption_locators.extend(
        [
            ("css", "div[contenteditable='true'][role='textbox']"),
            ("css", "div[data-e2e='video-caption'] div[contenteditable='true']"),
            ("xpath", "//div[@contenteditable='true' and (@role='textbox' or @spellcheck='false')][1]"),
        ]
    )

    post_locators = []
    if post_xpath:
        post_locators.append(("xpath", post_xpath))
    post_locators.extend(
        [
            ("xpath", "//button[contains(., 'Post')]"),
            ("xpath", "//button[contains(., 'Publish')]"),
            ("xpath", "//button[.//div[contains(., 'Post')] or .//div[contains(., 'Publish')]]"),
        ]
    )
    return {
        "upload": upload_locators,
        "caption": caption_locators,
        "post": post_locators,
    }


def create_tiktok_driver():
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    profile_dir = normalize_whitespace(os.getenv("TIKTOK_CHROME_PROFILE_DIR")) or default_chrome_profile_dir()
    profile_name = normalize_whitespace(os.getenv("TIKTOK_CHROME_PROFILE_NAME")) or "Default"
    headless = os.getenv("TIKTOK_HEADLESS", "false").lower() == "true"
    clone_profile = os.getenv("TIKTOK_CLONE_PROFILE", "true").lower() != "false"

    if not profile_dir:
        raise RuntimeError("Chrome user data directory was not found. Set TIKTOK_CHROME_PROFILE_DIR.")

    user_data_dir = Path(profile_dir)
    temp_root = None
    if clone_profile:
        profile_source = user_data_dir / profile_name
        if not profile_source.exists():
            raise RuntimeError(f"Chrome profile folder does not exist: {profile_source}")
        temp_root = Path(tempfile.mkdtemp(prefix="tiktok-chrome-profile-"))
        cloned_user_data = temp_root / "User Data"
        cloned_profile = cloned_user_data / profile_name
        cloned_user_data.mkdir(parents=True, exist_ok=True)
        local_state = user_data_dir / "Local State"
        if local_state.exists():
            try:
                shutil.copy2(local_state, cloned_user_data / "Local State")
            except OSError:
                pass
        copy_profile_directory(profile_source, cloned_profile)
        user_data_dir = cloned_user_data

    options = Options()
    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_argument(f"--profile-directory={profile_name}")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    if headless:
        options.add_argument("--headless=new")

    return webdriver.Chrome(options=options), str(user_data_dir), profile_name, temp_root


def check_tiktok_setup() -> None:
    driver, profile_dir, profile_name, temp_root = create_tiktok_driver()
    selectors = tiktok_selectors()
    try:
        driver.get("https://www.tiktok.com/upload?lang=en")
        if "/login" in driver.current_url:
            raise RuntimeError(
                "TikTok redirected to the login page. Close Chrome and set TIKTOK_CLONE_PROFILE=false to reuse the real logged-in profile, or log in again in the cloned profile."
            )
        _, selector = wait_for_first(driver, selectors["upload"], timeout_seconds=45)
        print(f"TikTok setup OK. Upload input found with selector: {selector}")
        print(f"Chrome profile: {profile_dir} :: {profile_name}")
    finally:
        driver.quit()
        if temp_root:
            shutil.rmtree(temp_root, ignore_errors=True)


def upload_to_tiktok(video_path: Path, bundle: ScriptBundle) -> None:
    from selenium.webdriver.common.keys import Keys

    driver, profile_dir, profile_name, temp_root = create_tiktok_driver()
    selectors = tiktok_selectors()
    caption = normalize_whitespace(f"{bundle.title} {bundle.description} {' '.join(bundle.hashtags)}")

    try:
        driver.get("https://www.tiktok.com/upload?lang=en")
        if "/login" in driver.current_url:
            raise RuntimeError(
                "TikTok redirected to login. Close Chrome and set TIKTOK_CLONE_PROFILE=false, or sign in again before uploading."
            )
        file_input, upload_selector = wait_for_first(driver, selectors["upload"], timeout_seconds=60)
        file_input.send_keys(str(video_path.resolve()))

        editor, caption_selector = wait_for_first(driver, selectors["caption"], timeout_seconds=90)
        editor.click()
        editor.send_keys(Keys.CONTROL, "a")
        editor.send_keys(caption)

        post_button, post_selector = wait_for_first(driver, selectors["post"], timeout_seconds=90, clickable=True)
        post_button.click()
        print(
            "TikTok upload submitted "
            f"(upload selector: {upload_selector}, caption selector: {caption_selector}, post selector: {post_selector}, profile: {profile_dir} :: {profile_name})"
        )
    finally:
        driver.quit()
        if temp_root:
            shutil.rmtree(temp_root, ignore_errors=True)


def main() -> None:
    load_dotenv()
    args = parse_args()
    args = prompt_if_missing(args)

    if args.youtube_auth_only:
        setup_youtube_auth()
        return

    if args.check_tiktok:
        check_tiktok_setup()
        return

    bundle = build_script_bundle(args)
    output_path = Path(args.output)
    render_spec = get_render_spec(args.resolution)
    background_image_path = resolve_optional_path(args.background_image)
    background_music_path = resolve_optional_path(args.background_music)

    if background_image_path is None and args.auto_background:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        generated_background_path = output_path.parent / f"{output_path.stem}_ai_background.png"
        background_image_path = generate_ai_background_image(
            bundle=bundle,
            output_path=generated_background_path,
            provider=args.visual_provider,
            style=args.background_style,
            render_spec=render_spec,
        )

    print(f"Generating video at {render_spec.label}...")
    build_video(
        bundle=bundle,
        output_path=output_path,
        voice=args.voice,
        background_image_path=background_image_path,
        background_music_path=background_music_path,
        music_volume=args.music_volume,
        subtitles_enabled=not args.no_subtitles,
        render_spec=render_spec,
        scene_visuals=args.scene_visuals,
        visual_provider=args.visual_provider,
        background_style=args.background_style,
        photorealistic=args.photorealistic,
        scene_prompt_provider=args.ai_provider,
        scene_prompt_model=get_ai_model(args.ai_provider, args.ai_model),
    )
    print(f"Video created at: {output_path}")

    if args.platform in {"youtube", "all"}:
        print("Uploading to YouTube...")
        try_upload_to_youtube(video_path=output_path, bundle=bundle, privacy=args.privacy)

    if args.platform in {"tiktok", "all"}:
        print("Uploading to TikTok...")
        upload_to_tiktok(video_path=output_path, bundle=bundle)


if __name__ == "__main__":
    main()
