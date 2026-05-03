"""Scheduler module for automated publishing jobs."""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = BASE_DIR / "data" / "config.json"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.postnews_core import run_once


def load_config() -> dict[str, Any]:
    """Load scheduler configuration."""
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_config(config: dict[str, Any]) -> None:
    """Persist scheduler configuration."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def get_timezone(name: str) -> ZoneInfo:
    """Return a configured timezone, falling back to Asia/Taipei."""
    try:
        return ZoneInfo(name or "Asia/Taipei")
    except ZoneInfoNotFoundError:
        return ZoneInfo("Asia/Taipei")


def is_auto_enabled(config: dict[str, Any]) -> bool:
    """Return whether automatic publishing is enabled."""
    return bool(config.get("scheduler", {}).get("enabled")) or bool(config.get("publisher", {}).get("enabled"))


def scheduler_enabled(config: dict[str, Any]) -> bool:
    """Return whether scheduler.enabled is true."""
    return bool(config.get("scheduler", {}).get("enabled"))


def full_result_text(result: Any) -> str:
    """Convert a publish result into readable JSON text."""
    try:
        return json.dumps(result, ensure_ascii=False, indent=2)
    except TypeError:
        return str(result)


def limit_message(text: str, max_length: int = 3900) -> str:
    """Keep Telegram notification messages within API limits."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "\n...内容过长，已截断"


def get_notify_chat_id(config: dict[str, Any]) -> str:
    """Get admin chat ID for scheduler notifications."""
    telegram = config.get("telegram", {})
    admin_user_ids = telegram.get("admin_user_ids") or []
    if admin_user_ids:
        return str(admin_user_ids[0])
    return ""


def notify_result(config: dict[str, Any], text: str) -> bool:
    """Send scheduler result to the configured admin chat only."""
    bot_token = str(config.get("telegram", {}).get("bot_token") or "")
    chat_id = get_notify_chat_id(config)
    if not bot_token or not chat_id:
        print("Auto post notify skipped: admin_user_ids empty or bot_token missing", flush=True)
        return False

    payload = json.dumps(
        {
            "chat_id": chat_id,
            "text": limit_message(text),
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response.read()
        print("Auto post notify sent", flush=True)
        return True
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="ignore")
        print(f"Auto post notify failed: {raw}", flush=True)
    except Exception as error:
        print(f"Auto post notify failed: {error}", flush=True)
    return False


def should_run_now(config: dict[str, Any], now: datetime) -> bool:
    """Check whether the scheduler should run on this tick."""
    if not scheduler_enabled(config):
        return False

    post_time = str(config.get("scheduler", {}).get("post_time") or "").strip()
    if not post_time or now.strftime("%H:%M") != post_time:
        return False

    today = now.date().isoformat()
    return config.get("last_run_date") != today


def run_scheduled_once(config: dict[str, Any], now: datetime) -> dict[str, Any]:
    """Run the publish workflow once and write last-run metadata."""
    auto_mode = str(config.get("auto_mode") or "loop").strip().lower()
    print(f"Auto mode: {auto_mode}", flush=True)

    result = run_once(game_name=None, allow_repeat=True)
    print(f"Selected game: {result.get('selected_game') or result.get('game_name') or result.get('forced_game_name') or ''}", flush=True)
    print(f"Reason: {result.get('reason') or ''}", flush=True)
    print(f"Auto post result: {full_result_text(result)}", flush=True)

    latest_config = load_config()
    latest_config["last_run_date"] = now.date().isoformat()
    latest_config["last_run_result"] = full_result_text(result)
    save_config(latest_config)

    notify_result(latest_config, "自动发布结果:\n" + full_result_text(result))
    return result


def scheduler_tick() -> dict[str, Any] | None:
    """Run one scheduler check. Returns result only when a publish was attempted."""
    config = load_config()
    scheduler_config = config.get("scheduler", {})
    timezone = get_timezone(str(scheduler_config.get("timezone") or "Asia/Taipei"))
    now = datetime.now(timezone)
    current_time = now.strftime("%H:%M")
    target_time = str(scheduler_config.get("post_time") or "").strip()
    enabled_text = str(scheduler_enabled(config)).lower()

    print(f"Scheduler tick: current={current_time} target={target_time or '未配置'} enabled={enabled_text}", flush=True)

    if not should_run_now(config, now):
        return None

    try:
        print("Auto post triggered", flush=True)
        return run_scheduled_once(config, now)
    except Exception as error:
        latest_config = load_config()
        latest_config["last_run_date"] = now.date().isoformat()
        error_result = {"ok": False, "message": f"自动发布异常: {error}"}
        latest_config["last_run_result"] = full_result_text(error_result)
        save_config(latest_config)
        print(f"Auto post result: {full_result_text(error_result)}", flush=True)
        notify_result(latest_config, "自动发布错误:\n" + full_result_text(error_result))
        return error_result


def start_scheduler(interval_seconds: int = 60) -> None:
    """Start the automated publishing scheduler loop."""
    print("Scheduler started", flush=True)
    while True:
        try:
            scheduler_tick()
        except Exception as error:
            print(f"Scheduler error: {error}", flush=True)
        time.sleep(interval_seconds)


def main() -> None:
    """Application entrypoint for scheduler execution."""
    start_scheduler()


if __name__ == "__main__":
    main()
