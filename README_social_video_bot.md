# Social Video Bot

This bot does four jobs:

1. Generate a script package from a topic using OpenAI, Gemini, OpenRouter, Hugging Face, or Ollama.
2. Turn that script into a vertical short-form video.
3. Upload the generated mp4 to YouTube via the official API.
4. Upload the same mp4 to TikTok through a logged-in Chrome profile.
5. Optionally generate a free AI background image or one AI image per action scene.

## Install

```powershell
pip install -r social_video_bot_requirements.txt
```

MoviePy needs ffmpeg available on PATH. If ffmpeg is not installed, install it first.

## Environment

Copy values from `.env.video_bot.example` into your existing `.env` file or export them in the shell.

Optional for AI script generation:

- `OPENAI_API_KEY`
- `GEMINI_API_KEY`
- `OPENROUTER_API_KEY`
- `HUGGINGFACE_API_KEY` or `HF_TOKEN`
- local `Ollama` server for `--ai-provider ollama`

Required for YouTube:

- `YOUTUBE_CLIENT_SECRETS_FILE`

Required for TikTok:

- `TIKTOK_CHROME_PROFILE_DIR`
- `TIKTOK_CHROME_PROFILE_NAME`

Optional video polish:

- `VIDEO_BOT_BACKGROUND_IMAGE`
- `VIDEO_BOT_VISUAL_PROVIDER`
- `VIDEO_BOT_BACKGROUND_STYLE`
- `VIDEO_BOT_RESOLUTION`
- `VIDEO_BOT_BACKGROUND_MUSIC`
- `VIDEO_BOT_MUSIC_VOLUME`

## Setup Helpers

Run YouTube OAuth once and save the token:

```powershell
python social_video_bot.py --youtube-auth-only
```

Check that TikTok upload opens with the configured Chrome profile:

```powershell
python social_video_bot.py --check-tiktok
```

If TikTok redirects to login while Chrome is already open, close Chrome once and set `TIKTOK_CLONE_PROFILE=false` in `.env` so Selenium can reuse the real signed-in profile directly.

## Example Commands

Generate script with automatic provider fallback, free AI background, then upload everywhere:

```powershell
python social_video_bot.py --topic "3 meo tiet kiem tien cho nguoi moi di lam" --generate-script --ai-provider auto --auto-background --visual-provider auto --platform all
```

Use Ollama locally for free script generation:

```powershell
python social_video_bot.py --topic "3 meo hoc tieng Anh" --generate-script --ai-provider ollama --auto-background --visual-provider pollinations --platform render
```

Use Hugging Face free tier for script and background:

```powershell
python social_video_bot.py --topic "5 meo lam video viral" --generate-script --ai-provider huggingface --auto-background --visual-provider huggingface --platform render
```

Create a photorealistic 4K video from action descriptions in your paragraph:

```powershell
python social_video_bot.py --title "Canh hanh dong" --text-file .\story.txt --scene-visuals --photorealistic --visual-provider pollinations --resolution vertical-4k --platform render --output output/action_4k.mp4
```

Render video only from a prepared script:

```powershell
python social_video_bot.py --title "3 meo tiet kiem" --text-file .\script.txt --hashtags "#meovat #shorts" --background-image .\abc.png --background-music .\music.mp3 --platform render
```

Render and upload to YouTube:

```powershell
python social_video_bot.py --title "3 meo tiet kiem" --text-file .\script.txt --description "Noi dung ngan" --hashtags "#meovat #shorts" --platform youtube
```

## Notes

- The first YouTube upload opens a browser window for OAuth approval.
- TikTok upload now has selector overrides through env vars if the current UI changes.
- Keep the configured Chrome profile already signed in to TikTok before running the bot.
- If `client_secret.json` is placed in this folder, the script will auto-detect it for YouTube OAuth.
- `--ai-provider auto` tries OpenAI, Gemini, OpenRouter, Hugging Face, then Ollama before falling back to a local script template.
- `--visual-provider auto` tries Pollinations first, then Hugging Face image generation for a free AI background.
- `--scene-visuals` generates one AI image per script scene instead of using one shared background.
- `--resolution vertical-4k` renders a 2160x3840 4K vertical video. Use `landscape-4k` for 3840x2160.