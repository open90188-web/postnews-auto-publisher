"""Core module for the automated post/news publishing workflow."""

from __future__ import annotations

import importlib.util
import json
import mimetypes
import os
import random
import ssl
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

import certifi


BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = BASE_DIR / "data" / "config.json"
POSTED_LOG_PATH = BASE_DIR / "data" / "posted_log.json"
LOCK_FILE = BASE_DIR / "data" / "postnews.lock"
LEGACY_BOT_PATH = Path("/Users/user/.openclaw/workspace/postnews_bot.py")

DEFAULT_GAME_SITE = "https://h5.game-app543.com/game"
PLACEHOLDER_VALUES = {
    "YOUR_TARGET_CHAT_ID",
    "YOUR_TELEGRAM_BOT_TOKEN",
    "YOUR_AI_API_KEY",
}


def load_config(config_path: str | Path = CONFIG_PATH) -> dict[str, Any]:
    """Load project configuration."""
    path = Path(config_path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def get_config_value(config: dict[str, Any], *paths: tuple[str, ...] | str, default: Any = "") -> Any:
    """Read the first available value from nested config paths."""
    for path in paths:
        keys = (path,) if isinstance(path, str) else path
        current: Any = config
        for key in keys:
            if not isinstance(current, dict) or key not in current:
                current = None
                break
            current = current[key]
        if current not in (None, ""):
            return current
    return default


def get_target_chat_ids(config: dict[str, Any]) -> list[str]:
    """Read Telegram target chat IDs from config.json."""
    raw_ids = get_config_value(
        config,
        ("telegram", "target_chat_ids"),
        "target_chat_ids",
        default=[],
    )
    if isinstance(raw_ids, str):
        raw_ids = [raw_ids]
    if not raw_ids:
        single_id = get_config_value(config, ("telegram", "target_chat_id"), "target_chat_id", default="")
        raw_ids = [single_id] if single_id else []
    return [
        str(chat_id).strip()
        for chat_id in raw_ids
        if str(chat_id).strip() and str(chat_id).strip() not in PLACEHOLDER_VALUES
    ]


def load_legacy_postnews_module() -> Any:
    """Load the existing postnews_bot.py module from the OpenClaw workspace."""
    if not LEGACY_BOT_PATH.exists():
        raise FileNotFoundError(f"Legacy bot file not found: {LEGACY_BOT_PATH}")

    spec = importlib.util.spec_from_file_location("openclaw_postnews_bot", LEGACY_BOT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load legacy bot module: {LEGACY_BOT_PATH}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def configure_legacy_module(module: Any, config: dict[str, Any]) -> None:
    """Apply current project config to the legacy publishing module."""
    module.BOT_TOKEN = get_config_value(config, ("telegram", "bot_token"), "bot_token", default="")
    module.GROK_KEY = get_config_value(
        config,
        "ai_api_key",
        ("ai", "api_key"),
        ("xai", "api_key"),
        ("openclaw", "ai_api_key"),
        default="",
    )
    module.TARGET_CHAT_IDS = get_target_chat_ids(config)
    module.GAME_SITE = get_config_value(
        config,
        "site_url",
        ("publisher", "site_url"),
        ("site", "url"),
        default=DEFAULT_GAME_SITE,
    )
    module.LOG_FILE = POSTED_LOG_PATH
    module.LOCK_FILE = LOCK_FILE
    module.WORKDIR = BASE_DIR
    module.post_to_telegram = lambda chat_id, image_value, caption: post_to_telegram(
        module.BOT_TOKEN,
        chat_id,
        image_value,
        caption,
    )


def ssl_context() -> ssl.SSLContext:
    """Create an SSL context using certifi certificates."""
    return ssl.create_default_context(cafile=certifi.where())


def parse_raw_response(raw: str) -> dict[str, Any]:
    """Parse a raw JSON response, preserving the original body."""
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            data.setdefault("raw", raw)
            return data
        return {"ok": False, "raw": raw}
    except json.JSONDecodeError:
        return {"ok": False, "raw": raw}


def read_http_error(error: urllib.error.HTTPError) -> dict[str, Any]:
    """Read the raw response body from an HTTPError."""
    raw = error.read().decode("utf-8", errors="ignore")
    parsed = parse_raw_response(raw)
    parsed.setdefault("ok", False)
    parsed.setdefault("status", error.code)
    parsed.setdefault("reason", error.reason)
    return parsed


def http_post_form_raw(url: str, data: dict[str, Any]) -> dict[str, Any]:
    """POST form data and return raw Telegram error details on failure."""
    payload = urllib.parse.urlencode(data).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"User-Agent": "Mozilla/5.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30, context=ssl_context()) as response:
            raw = response.read().decode("utf-8", errors="ignore")
            return parse_raw_response(raw)
    except urllib.error.HTTPError as error:
        return read_http_error(error)
    except Exception as error:
        return {"ok": False, "error": str(error), "raw": str(error)}


def post_to_telegram(bot_token: str, chat_id: str, image_value: str, caption: str) -> dict[str, Any]:
    """Send a Telegram photo and preserve raw errors for panel reporting."""
    url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"

    if isinstance(image_value, str) and image_value.startswith("http"):
        return http_post_form_raw(
            url,
            {
                "chat_id": chat_id,
                "photo": image_value,
                "caption": caption,
                "parse_mode": "HTML",
            },
        )

    if isinstance(image_value, str) and os.path.exists(image_value):
        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        mime_type = mimetypes.guess_type(image_value)[0] or "application/octet-stream"
        parts: list[bytes] = []

        def add_field(name: str, value: str) -> None:
            parts.append(f"--{boundary}\r\n".encode())
            parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
            parts.append(f"{value}\r\n".encode())

        add_field("chat_id", str(chat_id))
        add_field("caption", caption)
        add_field("parse_mode", "HTML")

        filename = os.path.basename(image_value)
        with open(image_value, "rb") as file:
            file_data = file.read()

        parts.append(f"--{boundary}\r\n".encode())
        parts.append(f'Content-Disposition: form-data; name="photo"; filename="{filename}"\r\n'.encode())
        parts.append(f"Content-Type: {mime_type}\r\n\r\n".encode())
        parts.append(file_data)
        parts.append(b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())

        request = urllib.request.Request(
            url,
            data=b"".join(parts),
            headers={
                "User-Agent": "Mozilla/5.0",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=30, context=ssl_context()) as response:
                raw = response.read().decode("utf-8", errors="ignore")
                return parse_raw_response(raw)
        except urllib.error.HTTPError as error:
            return read_http_error(error)
        except Exception as error:
            return {"ok": False, "error": str(error), "raw": str(error)}

    return {"ok": False, "error": f"invalid image_value: {image_value}", "raw": str(image_value)}


def normalize_result(result: dict[str, Any], target_chat_ids: list[str]) -> dict[str, Any]:
    """Attach channel IDs and raw error details to the publishing result."""
    results = result.get("results")
    if isinstance(results, list):
        for index, item in enumerate(results):
            if not isinstance(item, dict):
                continue
            if index < len(target_chat_ids):
                item.setdefault("chat_id", target_chat_ids[index])
            if not item.get("ok"):
                item.setdefault("raw_error", item.get("raw") or item.get("error") or item.get("description") or item)
    return result


def run_once(
    game_name: str | None = None,
    manual_game_name: str | None = None,
    allow_repeat: bool = False,
) -> dict[str, Any]:
    """Run the real publishing workflow once and return the publish result."""
    selected_game_name = game_name or manual_game_name
    config = load_config()
    auto_mode = str(config.get("auto_mode") or "loop").strip().lower()
    target_chat_ids = get_target_chat_ids(config)
    module = load_legacy_postnews_module()
    configure_legacy_module(module, config)

    if not module.BOT_TOKEN:
        return {"ok": False, "message": "bot_token 未配置，请先在 data/config.json 填写 telegram.bot_token"}
    if not target_chat_ids:
        return {"ok": False, "message": "target_chat_ids 未配置，请使用 /add_chat chat_id 添加频道或群组"}

    result = module.run_once(manual_game_name=selected_game_name)
    if not isinstance(result, dict):
        return {"ok": False, "message": "发布流程返回了无效结果", "raw_result": result}
    result = normalize_result(result, target_chat_ids)

    if selected_game_name:
        result.setdefault("selected_game", selected_game_name)
        result.setdefault("reason", "手动指定")
        return result

    if not allow_repeat or auto_mode == "strict" or not is_all_posted_result(result):
        result.setdefault("auto_mode", auto_mode)
        result.setdefault("selected_game", result.get("game_name", ""))
        result.setdefault("reason", "未发布" if not is_all_posted_result(result) else "全部已发过")
        return result

    forced_result = run_random_repeat(module, target_chat_ids, result)
    forced_result.setdefault("auto_mode", auto_mode)
    return forced_result


def is_all_posted_result(result: dict[str, Any]) -> bool:
    """Return whether the publishing workflow found no unposted games."""
    message = str(result.get("message") or "")
    return "所有游戏已发过" in message


def run_random_repeat(module: Any, target_chat_ids: list[str], previous_result: dict[str, Any]) -> dict[str, Any]:
    """Randomly publish one sheet game while ignoring posted_log."""
    rows = module.read_sheet()
    candidates = [row for row in rows if row.get("name") and not str(row.get("name")).startswith("http")]
    if not candidates:
        return {
            "ok": False,
            "message": "随机补位失败：没有可选游戏",
            "previous_result": previous_result,
            "reason": "随机补位",
        }

    selected = random.choice(candidates)
    selected_game = selected["name"]
    result = module.run_once(manual_game_name=selected_game)
    if not isinstance(result, dict):
        return {"ok": False, "message": "随机补位返回了无效结果", "raw_result": result}

    result = normalize_result(result, target_chat_ids)
    result["scheduler_forced_random"] = True
    result["forced_reason"] = previous_result.get("message", "所有游戏已发过")
    result["forced_game_name"] = selected_game
    result["selected_game"] = selected_game
    result["reason"] = "随机补位"
    return result


def run_once_scheduler() -> dict[str, Any]:
    """Backward-compatible scheduler entrypoint."""
    return run_once(game_name=None, allow_repeat=True)


def test_image(game_name: str) -> dict[str, Any]:
    """Scrape game detail and image data without publishing."""
    game_name = (game_name or "").strip()
    if not game_name:
        return {"ok": False, "message": "请提供游戏名，例如 /test_image 青楼大掌柜"}

    config = load_config()
    module = load_legacy_postnews_module()
    configure_legacy_module(module, config)

    scraped = module.scrape_game(game_name)
    images = scraped.get("images") or []
    return {
        "ok": True,
        "game_name": game_name,
        "found_detail": bool(scraped.get("url")),
        "detail_url": scraped.get("url", ""),
        "image_count": len(images),
        "first_image": images[0] if images else "",
    }


def collect_posts() -> list[Any]:
    """Collect candidate posts from configured sources."""
    # TODO: Move source collection logic from the legacy module when it is refactored.
    return []


def publish_post(post: dict[str, Any]) -> bool:
    """Publish a single post to the configured target channel."""
    # TODO: Move single-post publishing logic from the legacy module when needed.
    return False


def mark_posted(post: dict[str, Any], log_path: str | Path = POSTED_LOG_PATH) -> None:
    """Record a successfully published post."""
    entries = []
    path = Path(log_path)
    if path.exists():
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            entries = []
    entries.append(post)
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
