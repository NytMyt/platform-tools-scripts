import argparse
import importlib
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from html import escape, unescape
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

load_dotenv = None
try:
    dotenv_module = importlib.import_module("dotenv")
    load_dotenv = getattr(dotenv_module, "load_dotenv", None)
except ImportError:
    load_dotenv = None


def parse_env_value(raw: str) -> str:
    value = raw.strip()
    if not value:
        return ""
    if value[0] in {'"', "'"} and value[-1] == value[0]:
        return value[1:-1]
    if " #" in value:
        value = value.split(" #", 1)[0].rstrip()
    return value


def load_local_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, raw_value = stripped.split("=", 1)
            key = key.strip()
            if not key or key in os.environ:
                continue
            os.environ[key] = parse_env_value(raw_value)
    except OSError:
        return


if load_dotenv is not None:
    load_dotenv()
else:
    load_local_env_file()


WORKDIR = Path(__file__).resolve().parent
STATE_FILE = WORKDIR / "twitter_telegram_state.json"
INTERACTION_STATE_FILE = WORKDIR / "twitter_telegram_interaction_state.json"
DEFAULT_FEED_BASES = [
    "https://xcancel.com",
    "https://nitter.projectsegfau.lt",
    "https://nitter.tiekoetter.com",
    "https://nitter.privacyredirect.com",
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
    "https://nitter.space",
    "https://nitter.1d4.us",
    "https://nitter.net",
]

TWITTER_USERNAMES = [
    username.strip().lstrip("@")
    for username in os.getenv("TWITTER_USERNAMES", "").split(",")
    if username.strip()
]
TWITTER_POLL_SECONDS = max(30, int(os.getenv("TWITTER_POLL_SECONDS", "60")))
TWITTER_FETCH_LIMIT = min(10, max(1, int(os.getenv("TWITTER_FETCH_LIMIT", "5"))))
TWITTER_FEED_BASES = [
    base.rstrip("/")
    for base in os.getenv("TWITTER_FEED_BASES", ",".join(DEFAULT_FEED_BASES)).split(",")
    if base.strip()
]

TELEGRAM_TOKEN = parse_env_value(os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or "")
TELEGRAM_CHAT_ID = parse_env_value(os.getenv("TELEGRAM_CHAT_ID") or "")


def env_flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


INCLUDE_REPLIES = env_flag("TWITTER_INCLUDE_REPLIES", True)
INCLUDE_RETWEETS = env_flag("TWITTER_INCLUDE_RETWEETS", True)
SEND_EXISTING_ON_START = env_flag("TWITTER_SEND_EXISTING_ON_START", False)
TELEGRAM_NOTIFY_ON_START = env_flag("TELEGRAM_NOTIFY_ON_START", True)
TELEGRAM_PARSE_MODE = "HTML"
RSS_ERROR_BACKOFF_SECONDS = max(120, int(os.getenv("RSS_ERROR_BACKOFF_SECONDS", "600")))
RSS_429_BACKOFF_SECONDS = max(RSS_ERROR_BACKOFF_SECONDS, int(os.getenv("RSS_429_BACKOFF_SECONDS", "1800")))
RSS_REQUEST_TIMEOUT_SECONDS = max(5, int(os.getenv("RSS_REQUEST_TIMEOUT_SECONDS", "8")))
RSS_MAX_SUCCESSFUL_SOURCES = max(1, int(os.getenv("RSS_MAX_SUCCESSFUL_SOURCES", "3")))
INTERACTION_ALERTS_ENABLED = env_flag("INTERACTION_ALERTS_ENABLED", True)
INTERACTION_FETCH_LIMIT = min(10, max(1, int(os.getenv("INTERACTION_FETCH_LIMIT", "5"))))
INTERACTION_MAX_TRACKED_POSTS = min(5, max(1, int(os.getenv("INTERACTION_MAX_TRACKED_POSTS", "3"))))
INTERACTION_ERROR_BACKOFF_SECONDS = max(300, int(os.getenv("INTERACTION_ERROR_BACKOFF_SECONDS", "1800")))
INTERACTION_SEARCH_BASES = [
    base.rstrip("/")
    for base in os.getenv(
        "INTERACTION_SEARCH_BASES",
        "https://nitter.net,https://xcancel.com,https://nitter.tiekoetter.com,https://nitter.projectsegfau.lt",
    ).split(",")
    if base.strip()
]

feed_backoff_until: dict[str, float] = {}
feed_backoff_reason: dict[str, str] = {}
feed_backoff_logged_at: dict[str, float] = {}
interaction_backoff_until: dict[str, float] = {}
interaction_backoff_reason: dict[str, str] = {}
interaction_backoff_logged_at: dict[str, float] = {}


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


def now_ts() -> float:
    return time.time()


def backoff_seconds_for_error(message: str) -> int:
    lowered = message.lower()
    if "http 429" in lowered or "rate limit" in lowered:
        return RSS_429_BACKOFF_SECONDS
    return RSS_ERROR_BACKOFF_SECONDS


def is_in_backoff(username: str) -> tuple[bool, int]:
    until = feed_backoff_until.get(username.lower(), 0.0)
    remaining = int(until - now_ts())
    return remaining > 0, max(0, remaining)


def remember_feed_error(username: str, error_message: str) -> None:
    normalized_username = username.lower()
    delay = backoff_seconds_for_error(error_message)
    feed_backoff_until[normalized_username] = now_ts() + delay
    feed_backoff_reason[normalized_username] = error_message
    feed_backoff_logged_at.pop(normalized_username, None)


def clear_feed_backoff(username: str) -> None:
    normalized_username = username.lower()
    feed_backoff_until.pop(normalized_username, None)
    feed_backoff_reason.pop(normalized_username, None)
    feed_backoff_logged_at.pop(normalized_username, None)


def maybe_log_backoff_skip(username: str, remaining_seconds: int) -> None:
    normalized_username = username.lower()
    current_time = now_ts()
    last_logged = feed_backoff_logged_at.get(normalized_username, 0.0)
    if current_time - last_logged < 300:
        return
    reason = feed_backoff_reason.get(normalized_username, "feed unavailable")
    log(f"@{normalized_username}: backing off for {remaining_seconds}s due to: {reason}")
    feed_backoff_logged_at[normalized_username] = current_time


def load_json_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return data


def load_state() -> dict[str, str]:
    data = load_json_state(STATE_FILE)
    return {str(key).lower(): str(value) for key, value in data.items()}


def save_state(state: dict[str, str]) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def load_interaction_state() -> dict[str, dict[str, list[str]]]:
    data = load_json_state(INTERACTION_STATE_FILE)
    normalized: dict[str, dict[str, list[str]]] = {}
    for username, posts in data.items():
        if not isinstance(posts, dict):
            continue
        normalized_username = str(username).lower()
        normalized[normalized_username] = {}
        for post_id, seen_ids in posts.items():
            if isinstance(seen_ids, list):
                normalized[normalized_username][str(post_id)] = [str(item) for item in seen_ids]
    return normalized


def save_interaction_state(state: dict[str, dict[str, list[str]]]) -> None:
    INTERACTION_STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def interaction_backoff_key(username: str, post_id: str) -> str:
    return f"{username.lower()}:{post_id}"


def remember_interaction_error(username: str, post_id: str, error_message: str) -> None:
    key = interaction_backoff_key(username, post_id)
    interaction_backoff_until[key] = now_ts() + INTERACTION_ERROR_BACKOFF_SECONDS
    interaction_backoff_reason[key] = error_message
    interaction_backoff_logged_at.pop(key, None)


def clear_interaction_backoff(username: str, post_id: str) -> None:
    key = interaction_backoff_key(username, post_id)
    interaction_backoff_until.pop(key, None)
    interaction_backoff_reason.pop(key, None)
    interaction_backoff_logged_at.pop(key, None)


def is_interaction_in_backoff(username: str, post_id: str) -> tuple[bool, int]:
    key = interaction_backoff_key(username, post_id)
    remaining = int(interaction_backoff_until.get(key, 0.0) - now_ts())
    return remaining > 0, max(0, remaining)


def maybe_log_interaction_backoff(username: str, post_id: str, remaining_seconds: int) -> None:
    key = interaction_backoff_key(username, post_id)
    current_time = now_ts()
    last_logged = interaction_backoff_logged_at.get(key, 0.0)
    if current_time - last_logged < 600:
        return
    reason = interaction_backoff_reason.get(key, "interaction search unavailable")
    log(f"@{username.lower()}: interaction search backoff for post {post_id} {remaining_seconds}s due to: {reason}")
    interaction_backoff_logged_at[key] = current_time


def require_config() -> None:
    missing: list[str] = []
    if not TWITTER_USERNAMES:
        missing.append("TWITTER_USERNAMES")
    if not TELEGRAM_TOKEN:
        missing.append("TELEGRAM_TOKEN or TELEGRAM_BOT_TOKEN")
    if not TELEGRAM_CHAT_ID:
        missing.append("TELEGRAM_CHAT_ID")
    if missing:
        joined = ", ".join(missing)
        raise SystemExit(f"Missing configuration: {joined}")


def build_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8",
    }
    if extra:
        headers.update(extra)
    return headers


def http_text_get(url: str, headers: dict[str, str] | None = None) -> str:
    request = Request(url, headers=build_headers(headers), method="GET")
    try:
        with urlopen(request, timeout=RSS_REQUEST_TIMEOUT_SECONDS) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return response.read().decode(charset, errors="replace")
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body[:300]}") from exc
    except URLError as exc:
        raise RuntimeError(f"Network error: {exc}") from exc


def http_form_post(url: str, data: dict[str, str]) -> None:
    body = urlencode(data).encode("utf-8")
    request = Request(url, data=body, method="POST")
    request.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urlopen(request, timeout=20):
            return
    except HTTPError as exc:
        response_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram HTTP {exc.code}: {response_body}") from exc
    except URLError as exc:
        raise RuntimeError(f"Telegram network error: {exc}") from exc


def strip_html(text: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", text)
    return " ".join(unescape(without_tags).replace("\r", " ").split())


def normalize_text(text: str) -> str:
    compact = " ".join(text.replace("\r", " ").split())
    return compact[:900] + ("..." if len(compact) > 900 else "")


def extract_status_id(link: str) -> str:
    match = re.search(r"/status/(\d+)", link)
    if not match:
        raise RuntimeError(f"Cannot determine tweet id from link: {link}")
    return match.group(1)


def classify_entry(text: str, title: str) -> str:
    lowered_title = title.lower()
    lowered_text = text.lower()
    if lowered_title.startswith("rt by") or lowered_text.startswith("rt by"):
        return "Retweet"
    if lowered_text.startswith("@"):
        return "Reply"
    return "Tweet"


def feed_urls_for_username(username: str) -> list[str]:
    return [f"{base}/{username}/rss" for base in TWITTER_FEED_BASES]


def interaction_search_urls(query: str) -> list[str]:
    encoded = urlencode({"f": "tweets", "q": query})
    return [f"{base}/search/rss?{encoded}" for base in INTERACTION_SEARCH_BASES]


def parse_feed(xml_text: str, username: str) -> list[dict[str, str]]:
    root = ET.fromstring(xml_text.lstrip("\ufeff\r\n\t "))
    channel = root.find("channel")
    if channel is None:
        raise RuntimeError(f"Invalid RSS feed for @{username}")

    title_text = channel.findtext("title", default=f"@{username}")
    lowered_title_text = title_text.lower()
    if "not yet whitelisted" in lowered_title_text:
        raise RuntimeError(f"Feed source refused this RSS client for @{username}")
    display_name = re.sub(r"\s*/\s*(Nitter|XCancel)\s*$", "", title_text, flags=re.IGNORECASE).strip()
    if display_name.startswith("@"): 
        display_name = display_name[1:]

    entries: list[dict[str, str]] = []
    for item in channel.findall("item")[:TWITTER_FETCH_LIMIT]:
        link = (item.findtext("link") or item.findtext("guid") or "").strip()
        if not link:
            continue
        try:
            tweet_id = extract_status_id(link)
        except RuntimeError:
            continue
        title = strip_html(item.findtext("title", default=""))
        description = strip_html(item.findtext("description", default=""))
        text = normalize_text(description or title)
        entries.append(
            {
                "id": tweet_id,
                "username": username,
                "display_name": display_name or username,
                "title": title,
                "text": text,
                "created_at": (item.findtext("pubDate") or "").strip(),
                "link": re.sub(r"https?://(www\.)?(xcancel\.com|[^/]*nitter[^/]*)", "https://x.com", link),
                "kind": classify_entry(text, title),
            }
        )
    if not entries:
        raise RuntimeError(f"Feed had no usable tweet items for @{username}")
    return entries


def fetch_recent_tweets(username: str) -> list[dict[str, str]]:
    errors: list[str] = []
    merged_entries: dict[str, dict[str, str]] = {}
    working_sources: list[str] = []

    for url in feed_urls_for_username(username):
        try:
            xml_text = http_text_get(url)
            entries = parse_feed(xml_text, username)
            if entries:
                working_sources.append(url)
                for entry in entries:
                    entry_id = entry["id"]
                    current = merged_entries.get(entry_id)
                    if current is None:
                        merged_entries[entry_id] = entry
                        continue
                    if len(entry.get("text", "")) > len(current.get("text", "")):
                        merged_entries[entry_id] = entry
                if len(working_sources) >= RSS_MAX_SUCCESSFUL_SOURCES:
                    break
        except Exception as exc:
            errors.append(f"{url} -> {exc}")

    if merged_entries:
        chosen_sources = ", ".join(working_sources[:3])
        if len(working_sources) > 3:
            chosen_sources += f" (+{len(working_sources) - 3} more)"
        log(f"@{username}: merged feeds from {chosen_sources}")
        merged_list = sorted(merged_entries.values(), key=lambda item: int(item["id"]), reverse=True)
        return merged_list[:TWITTER_FETCH_LIMIT]

    joined = " | ".join(errors[:3])
    raise RuntimeError(f"All RSS feeds failed for @{username}: {joined}")


def fetch_interaction_results(query: str, username_hint: str) -> list[dict[str, str]]:
    errors: list[str] = []
    merged_entries: dict[str, dict[str, str]] = {}

    for url in interaction_search_urls(query):
        try:
            xml_text = http_text_get(url).lstrip("\ufeff\r\n\t ")
            if not xml_text:
                raise RuntimeError("Empty search response")
            entries = parse_feed(xml_text, username_hint)
            for entry in entries[:INTERACTION_FETCH_LIMIT]:
                merged_entries.setdefault(entry["id"], entry)
        except Exception as exc:
            errors.append(f"{url} -> {exc}")

    if merged_entries:
        return sorted(merged_entries.values(), key=lambda item: int(item["id"]), reverse=True)[:INTERACTION_FETCH_LIMIT]

    if errors:
        raise RuntimeError(" | ".join(errors[:3]))
    return []


def format_message(entry: dict[str, str]) -> str:
    username = entry["username"]
    display_name = escape(entry["display_name"])
    text = escape(entry["text"])
    created_at = escape(entry["created_at"])
    kind = escape(entry["kind"])
    link = entry["link"]

    return (
        f"<b>{kind} moi tu X/Twitter</b>\n"
        f"<b>{display_name}</b> (@{escape(username)})\n"
        f"<code>{created_at}</code>\n\n"
        f"{text}\n\n"
        f"<a href=\"{link}\">Mo bai dang</a>"
    )


def format_force_resend_message(entry: dict[str, str]) -> str:
    return "<b>[TEST] Force resend latest visible post</b>\n\n" + format_message(entry)


def format_interaction_message(owner_username: str, parent_entry: dict[str, str], interaction_entry: dict[str, str]) -> str:
    actor_name = escape(interaction_entry.get("display_name") or interaction_entry.get("username") or "Unknown")
    actor_username = escape(interaction_entry.get("username") or "unknown")
    interaction_text = escape(interaction_entry.get("text") or interaction_entry.get("title") or "")
    interaction_link = interaction_entry.get("link") or f"https://x.com/{interaction_entry.get('username', '')}/status/{interaction_entry.get('id', '')}"
    parent_link = parent_entry.get("link") or f"https://x.com/{owner_username}/status/{parent_entry['id']}"
    parent_text = escape((parent_entry.get("text") or "")[:280])

    return (
        "<b>Co tuong tac moi vao bai viet</b>\n"
        f"Tai khoan duoc theo doi: @{escape(owner_username)}\n"
        f"Nguoi tuong tac: <b>{actor_name}</b> (@{actor_username})\n\n"
        f"<b>Noi dung tuong tac:</b>\n{interaction_text}\n\n"
        f"<b>Bai goc:</b>\n{parent_text}\n\n"
        f"<a href=\"{interaction_link}\">Mo tuong tac</a> | <a href=\"{parent_link}\">Mo bai goc</a>"
    )


def format_startup_message() -> str:
    watched = ", ".join(f"@{escape(name)}" for name in TWITTER_USERNAMES)
    return (
        "<b>Bot Twitter -> Telegram da khoi dong</b>\n"
        f"Dang theo doi: {watched}\n"
        f"Chu ky quet: <code>{TWITTER_POLL_SECONDS}s</code>"
    )


def send_telegram(message: str) -> None:
    http_form_post(
        f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
        data={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": TELEGRAM_PARSE_MODE,
            "disable_web_page_preview": "false",
        },
    )


def should_include_entry(entry: dict[str, str]) -> bool:
    kind = entry["kind"]
    if kind == "Reply" and not INCLUDE_REPLIES:
        return False
    if kind == "Retweet" and not INCLUDE_RETWEETS:
        return False
    return True


def find_new_interactions_for_user(
    username: str,
    recent_posts: list[dict[str, str]],
    interaction_state: dict[str, dict[str, list[str]]],
) -> int:
    if not INTERACTION_ALERTS_ENABLED:
        return 0

    normalized_username = username.lower()
    owner_state = interaction_state.setdefault(normalized_username, {})
    sent_count = 0
    tracked_posts = [post for post in recent_posts if post.get("kind") == "Tweet"][:INTERACTION_MAX_TRACKED_POSTS]

    for post in tracked_posts:
        post_id = post["id"]
        seen_ids = set(owner_state.get(post_id, []))
        in_backoff, remaining_seconds = is_interaction_in_backoff(normalized_username, post_id)
        if in_backoff:
            maybe_log_interaction_backoff(normalized_username, post_id, remaining_seconds)
            continue
        try:
            interactions = fetch_interaction_results(f"conversation_id:{post_id}", normalized_username)
            clear_interaction_backoff(normalized_username, post_id)
        except Exception as exc:
            error_message = str(exc)
            remember_interaction_error(normalized_username, post_id, error_message)
            log(f"@{normalized_username}: interaction search unavailable for {post_id}: {error_message}")
            continue

        new_seen_ids = list(seen_ids)
        for interaction in sorted(interactions, key=lambda item: int(item["id"])):
            interaction_id = interaction["id"]
            interaction_user = interaction.get("username", "").lower()
            if interaction_id == post_id or interaction_user == normalized_username or interaction_id in seen_ids:
                continue
            send_telegram(format_interaction_message(normalized_username, post, interaction))
            log(f"@{normalized_username}: interaction alert sent for post {post_id} via {interaction_id}")
            new_seen_ids.append(interaction_id)
            sent_count += 1

        owner_state[post_id] = new_seen_ids[-50:]

    return sent_count


def process_user(
    username: str,
    state: dict[str, str],
    bootstrap_only: bool,
    interaction_state: dict[str, dict[str, list[str]]] | None = None,
) -> int:
    normalized_username = username.lower()
    in_backoff, remaining_seconds = is_in_backoff(normalized_username)
    if in_backoff:
        maybe_log_backoff_skip(normalized_username, remaining_seconds)
        return 0

    tweets = [entry for entry in fetch_recent_tweets(normalized_username) if should_include_entry(entry)]
    clear_feed_backoff(normalized_username)
    interaction_alerts = 0
    if not tweets:
        log(f"@{normalized_username}: no tweets found")
        return 0

    if interaction_state is not None:
        interaction_alerts = find_new_interactions_for_user(normalized_username, tweets, interaction_state)

    tweets_sorted = sorted(tweets, key=lambda item: int(item["id"]))
    latest_seen = state.get(normalized_username)
    highest_id = tweets_sorted[-1]["id"]

    if latest_seen is None:
        state[normalized_username] = highest_id
        if bootstrap_only:
            log(f"@{normalized_username}: initialized at tweet {highest_id}")
            return 0

    new_tweets = [tweet for tweet in tweets_sorted if latest_seen is None or int(tweet["id"]) > int(latest_seen)]
    if latest_seen is None and not bootstrap_only:
        new_tweets = tweets_sorted

    if not new_tweets:
        state[normalized_username] = highest_id
        log(f"@{normalized_username}: no new posts")
        return interaction_alerts

    for tweet in new_tweets:
        send_telegram(format_message(tweet))
        log(f"@{normalized_username}: sent tweet {tweet['id']}")

    state[normalized_username] = highest_id
    return len(new_tweets) + interaction_alerts


def resolve_force_resend_targets(raw_value: str | None) -> list[str]:
    if raw_value is None or raw_value == "__ALL__":
        return TWITTER_USERNAMES
    targets = [item.strip().lstrip("@") for item in raw_value.split(",") if item.strip()]
    if not targets:
        raise SystemExit("No usernames provided for --force-resend-latest")
    return targets


def force_resend_latest_visible_posts(raw_targets: str | None, update_state: bool = False) -> int:
    usernames = resolve_force_resend_targets(raw_targets)
    sent_count = 0
    state = load_state() if update_state else None

    for username in usernames:
        normalized_username = username.lower()
        try:
            tweets = [entry for entry in fetch_recent_tweets(normalized_username) if should_include_entry(entry)]
            if not tweets:
                log(f"@{normalized_username}: no visible posts available for force resend")
                continue
            latest_entry = max(tweets, key=lambda item: int(item["id"]))
            send_telegram(format_force_resend_message(latest_entry))
            if state is not None:
                state[normalized_username] = latest_entry["id"]
            log(f"@{normalized_username}: force resent latest visible post {latest_entry['id']}")
            sent_count += 1
        except Exception as exc:
            log(f"@{normalized_username}: force resend failed: {exc}")

    if state is not None:
        save_state(state)

    return sent_count


def run_once(state: dict[str, str]) -> int:
    sent_count = 0
    bootstrap_only = not SEND_EXISTING_ON_START
    interaction_state = load_interaction_state() if INTERACTION_ALERTS_ENABLED else None

    for username in TWITTER_USERNAMES:
        should_bootstrap = bootstrap_only and username.lower() not in state
        try:
            sent_count += process_user(
                username,
                state,
                bootstrap_only=should_bootstrap,
                interaction_state=interaction_state,
            )
        except Exception as exc:
            error_message = str(exc)
            remember_feed_error(username, error_message)
            log(f"@{username.lower()}: feed error, entering backoff: {error_message}")

    save_state(state)
    if interaction_state is not None:
        save_interaction_state(interaction_state)
    return sent_count


def main() -> int:
    parser = argparse.ArgumentParser(description="Forward new public X/Twitter posts to Telegram without the official API.")
    parser.add_argument("--once", action="store_true", help="Check one time and exit.")
    parser.add_argument("--test-telegram", action="store_true", help="Send a Telegram test message and exit.")
    parser.add_argument(
        "--force-resend-latest",
        nargs="?",
        const="__ALL__",
        help="Force resend the latest visible post from one username, a comma-separated list, or all tracked accounts if omitted.",
    )
    parser.add_argument(
        "--force-resend-latest-and-update-state",
        nargs="?",
        const="__ALL__",
        help="Force resend the latest visible post and update saved state for one username, a comma-separated list, or all tracked accounts if omitted.",
    )
    args = parser.parse_args()

    require_config()

    if args.test_telegram:
        send_telegram("<b>Test Telegram</b>\nBot dang gui tin nhan binh thuong.")
        log("Telegram test message sent")
        return 0

    if args.force_resend_latest is not None:
        sent_count = force_resend_latest_visible_posts(args.force_resend_latest)
        log(f"Force resend completed, sent {sent_count} message(s)")
        return 0

    if args.force_resend_latest_and_update_state is not None:
        sent_count = force_resend_latest_visible_posts(args.force_resend_latest_and_update_state, update_state=True)
        log(f"Force resend with state update completed, sent {sent_count} message(s)")
        return 0

    state = load_state()

    log(f"Watching {len(TWITTER_USERNAMES)} account(s): {', '.join('@' + name for name in TWITTER_USERNAMES)}")
    log(f"Source mode: public RSS feeds")
    log(f"Poll interval: {TWITTER_POLL_SECONDS}s")

    if TELEGRAM_NOTIFY_ON_START:
        try:
            send_telegram(format_startup_message())
            log("Startup notification sent to Telegram")
        except Exception as exc:
            log(f"Startup Telegram error: {exc}")

    while True:
        try:
            sent_count = run_once(state)
            if sent_count:
                log(f"Sent {sent_count} notification(s)")
            else:
                log("No new posts across tracked accounts")
        except KeyboardInterrupt:
            log("Stopped by user")
            return 0
        except Exception as exc:
            log(f"Loop error: {exc}")

        if args.once:
            return 0

        time.sleep(TWITTER_POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())