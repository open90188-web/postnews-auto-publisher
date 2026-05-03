"""OpenClaw Skill entrypoint for the postnews auto publisher."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from bot.tg_panel_bot import POSTED_LOG_PATH
from bot.tg_panel_bot import add_target_chat
from bot.tg_panel_bot import format_posted_log
from bot.tg_panel_bot import format_settings
from bot.tg_panel_bot import format_status
from bot.tg_panel_bot import load_config
from bot.tg_panel_bot import load_json
from bot.tg_panel_bot import remove_target_chat
from bot.tg_panel_bot import set_auto_publish
from bot.tg_panel_bot import set_post_time
from bot.tg_panel_bot import set_site_url
from core.postnews_core import run_once
from core.postnews_core import test_image


SUPPORTED_ACTIONS = {
    "postnews",
    "status",
    "settings",
    "posted",
    "test_image",
    "auto_on",
    "auto_off",
    "set_time",
    "set_site",
    "add_chat",
    "remove_chat",
}


def load_payload() -> dict[str, Any]:
    """Load JSON or key=value payload from argv or stdin."""
    if len(sys.argv) > 1:
        raw_args = sys.argv[1:]
        if all("=" in arg for arg in raw_args):
            return parse_key_value_args(raw_args)
        raw = " ".join(raw_args)
    else:
        raw = sys.stdin.read().strip()

    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        return {"action": "", "_error": f"Invalid JSON payload: {error}"}
    return payload if isinstance(payload, dict) else {"action": "", "_error": "Payload must be a JSON object."}


def parse_key_value_args(args: list[str]) -> dict[str, Any]:
    """Parse OpenClaw runtime style key=value arguments."""
    payload: dict[str, Any] = {}
    for arg in args:
        key, value = arg.split("=", 1)
        payload[key.strip()] = value.strip()
    return payload


def response(ok: bool, message: str, data: Any | None = None) -> dict[str, Any]:
    """Build a consistent skill response."""
    result: dict[str, Any] = {
        "ok": ok,
        "message": message,
    }
    if data is not None:
        result["data"] = data
    return result


def run_skill(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run the OpenClaw skill action."""
    payload = payload or {}
    if payload.get("_error"):
        return response(False, str(payload["_error"]))

    action = str(payload.get("action") or "").strip()
    if action not in SUPPORTED_ACTIONS:
        return response(False, f"Unsupported action: {action}", {"supported_actions": sorted(SUPPORTED_ACTIONS)})

    if action == "postnews":
        result = run_once(game_name=payload.get("game_name") or None)
        return response(bool(result.get("ok")), str(result.get("message") or "postnews completed"), result)

    if action == "status":
        return response(True, format_status())

    if action == "settings":
        return response(True, format_settings(load_config()))

    if action == "posted":
        posted_log = load_json(POSTED_LOG_PATH, [])
        return response(True, format_posted_log(posted_log))

    if action == "test_image":
        game_name = str(payload.get("game_name") or "").strip()
        result = test_image(game_name)
        return response(bool(result.get("ok")), str(result.get("message") or "test_image completed"), result)

    if action == "auto_on":
        return response(True, set_auto_publish(True))

    if action == "auto_off":
        return response(True, set_auto_publish(False))

    if action == "set_time":
        post_time = str(payload.get("post_time") or "").strip()
        message = set_post_time(post_time)
        return response(not message.startswith("时间格式错误"), message)

    if action == "set_site":
        site_url = str(payload.get("site_url") or "").strip()
        message = set_site_url(site_url)
        return response(not message.startswith("URL 格式错误"), message)

    if action == "add_chat":
        chat_id = str(payload.get("chat_id") or "").strip()
        message = add_target_chat(chat_id)
        return response(not message.startswith("请提供"), message)

    if action == "remove_chat":
        chat_id = str(payload.get("chat_id") or "").strip()
        message = remove_target_chat(chat_id)
        return response(not message.startswith("请提供"), message)

    return response(False, f"Unhandled action: {action}")


def main() -> None:
    """CLI entrypoint used by OpenClaw."""
    result = run_skill(load_payload())
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
