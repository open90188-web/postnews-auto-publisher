"""Telegram control panel bot entrypoint.

This first version uses Telegram Bot HTTP API polling directly, so it can run
without webhook setup.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = BASE_DIR / "data" / "config.json"
POSTED_LOG_PATH = BASE_DIR / "data" / "posted_log.json"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.postnews_core import get_target_chat_ids
from core.postnews_core import run_once as run_postnews_once
from core.postnews_core import test_image as test_postnews_image
from scheduler.scheduler import start_scheduler

BOT_TOKEN = ""
API_BASE = ""

COMMAND_ACTIONS = {
    "/start": "start",
    "/panel": "panel",
    "/postnews": "post_now",
    "/poststatus": "status",
    "/status": "status",
    "/settings": "settings",
    "/posted": "posted",
    "/add_chat": "add_chat",
    "/remove_chat": "remove_chat",
    "/set_site": "set_site",
    "/set_time": "set_time",
    "/test_image": "test_image",
    "/test_auto_post": "test_auto_post",
    "/auto_on": "auto_on",
    "/auto_off": "auto_off",
    "/help": "help",
}

PANEL_BUTTONS = [
    [("▶️ 立即发布", "post_now"), ("📊 查看状态", "status")],
    [("⚙️ 当前设置", "settings"), ("📚 已发标题", "posted")],
    [("➕ 添加频道", "add_chat"), ("✏️ 修改网站", "set_site")],
    [("⏰ 修改发布时间", "set_time"), ("🖼 测试抓图", "test_image")],
    [("✅ 开启自动发布", "auto_on"), ("⛔ 关闭自动发布", "auto_off")],
]


def load_json(path: Path, default: Any) -> Any:
    """Load JSON data from disk."""
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data: Any) -> None:
    """Save JSON data to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def load_config() -> dict[str, Any]:
    """Load bot and publishing configuration."""
    return load_json(CONFIG_PATH, {})


def save_config(config: dict[str, Any]) -> None:
    """Persist bot and publishing configuration."""
    save_json(CONFIG_PATH, config)


def mask_secret(value: Any) -> str:
    """Mask a token or API key for display."""
    text = str(value or "")
    if not text:
        return "未配置"
    if len(text) <= 10:
        return text[:2] + "***"
    return text[:6] + "***" + text[-4:]


def get_site_url(config: dict[str, Any]) -> str:
    """Read current site URL."""
    return str(config.get("site_url") or config.get("publisher", {}).get("site_url") or "")


def get_auto_enabled(config: dict[str, Any]) -> bool:
    """Read current auto publishing status."""
    scheduler_enabled = bool(config.get("scheduler", {}).get("enabled"))
    publisher_enabled = bool(config.get("publisher", {}).get("enabled"))
    return scheduler_enabled or publisher_enabled


def get_post_time(config: dict[str, Any]) -> str:
    """Read configured publish time."""
    return str(config.get("scheduler", {}).get("post_time") or "")


def get_timezone(config: dict[str, Any]) -> str:
    """Read scheduler timezone."""
    return str(config.get("scheduler", {}).get("timezone") or "")


def get_last_run_date(config: dict[str, Any]) -> str:
    """Read the latest automatic publish execution date."""
    return str(config.get("last_run_date") or config.get("scheduler", {}).get("last_run_date") or "")


def get_last_run_result(config: dict[str, Any]) -> str:
    """Read the latest automatic publish execution result."""
    return str(config.get("last_run_result") or config.get("scheduler", {}).get("last_run_result") or "")


def missing_config_tips(config: dict[str, Any]) -> list[str]:
    """Return setup tips for missing required config."""
    tips = []
    if not config.get("telegram", {}).get("bot_token"):
        tips.append("telegram.bot_token 未配置：请在 data/config.json 填写")
    if not get_target_chat_ids(config):
        tips.append("target_chat_ids 未配置：使用 /add_chat chat_id")
    if not get_site_url(config):
        tips.append("site_url 未配置：使用 /set_site URL")
    return tips


def load_bot_token() -> str:
    """Load Telegram bot token from environment or config.json."""
    config = load_config()
    return os.getenv("TELEGRAM_BOT_TOKEN") or config.get("telegram", {}).get("bot_token", "")


def telegram_api(method: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Call Telegram Bot API."""
    if not API_BASE:
        raise RuntimeError("Telegram Bot API is not initialized.")

    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(f"{API_BASE}/{method}", data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def send_message(chat_id: int | str, text: str, reply_markup: dict[str, Any] | None = None) -> None:
    """Send a Telegram message."""
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    telegram_api("sendMessage", payload)


def answer_callback_query(callback_query_id: str) -> None:
    """Acknowledge a Telegram inline keyboard callback."""
    telegram_api("answerCallbackQuery", {"callback_query_id": callback_query_id})


def build_panel_keyboard() -> dict[str, Any]:
    """Build the inline keyboard for the control panel."""
    return {
        "inline_keyboard": [
            [{"text": text, "callback_data": action} for text, action in row]
            for row in PANEL_BUTTONS
        ]
    }


def send_panel(chat_id: int | str) -> None:
    """Send the Telegram control panel with inline keyboard."""
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "▶️ 立即发布", "callback_data": "post_now"},
                {"text": "📊 查看状态", "callback_data": "status"},
            ],
            [
                {"text": "⚙️ 当前设置", "callback_data": "settings"},
                {"text": "📚 已发记录", "callback_data": "posted"},
            ],
            [
                {"text": "➕ 添加频道", "callback_data": "add_chat"},
                {"text": "📝 修改网站", "callback_data": "set_site"},
            ],
            [
                {"text": "⏰ 修改发布时间", "callback_data": "set_time"},
                {"text": "🧪 测试抓图", "callback_data": "test_image"},
            ],
            [
                {"text": "✅ 开启自动发布", "callback_data": "auto_on"},
                {"text": "❌ 关闭自动发布", "callback_data": "auto_off"},
            ],
        ]
    }
    send_message(chat_id, "📢 发布控制面板", reply_markup=keyboard)


def format_settings(config: dict[str, Any]) -> str:
    """Format current settings for Telegram output."""
    telegram = config.get("telegram", {})
    lines = [
        "当前设置:",
        f"bot_token: {mask_secret(telegram.get('bot_token'))}",
        f"ai_api_key: {mask_secret(config.get('ai_api_key'))}",
        f"target_chat_ids: {get_target_chat_ids(config)}",
        f"site_url: {get_site_url(config) or '未配置'}",
        f"auto_enabled: {get_auto_enabled(config)}",
        f"post_time: {get_post_time(config) or '未配置'}",
        f"timezone: {get_timezone(config) or '未配置'}",
    ]

    tips = missing_config_tips(config)
    if tips:
        lines.append("")
        lines.append("需要补齐:")
        lines.extend(tips)
    return "\n".join(lines)


def format_posted_log(posted_log: list[Any]) -> str:
    """Format posted title log for Telegram output."""
    if not posted_log:
        return "暂无记录"

    lines = ["最近 20 个已发游戏:"]
    for index, item in enumerate(posted_log[-20:], start=1):
        if isinstance(item, dict):
            title = item.get("game_name") or item.get("title") or item.get("text") or json.dumps(item, ensure_ascii=False)
            posted_at = item.get("posted_at") or item.get("time") or item.get("date") or "未知时间"
        else:
            title = str(item)
            posted_at = "未知时间"
        lines.append(f"{index}. {title} - {posted_at}")
    return "\n".join(lines)


def compact_json(data: Any) -> str:
    """Format raw data compactly for Telegram output."""
    if isinstance(data, str):
        return data
    return json.dumps(data, ensure_ascii=False, indent=2)


def limit_message(text: str, max_length: int = 3900) -> str:
    """Keep Telegram messages under the API text limit."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "\n...内容过长，已截断"


def format_publish_result(result: dict[str, Any]) -> str:
    """Format a run_once result for the Telegram panel."""
    lines = [str(result.get("message") or "发布流程已完成")]

    game_name = result.get("game_name")
    if game_name:
        lines.append(f"游戏: {game_name}")

    source_url = result.get("source_url")
    if source_url:
        lines.append(f"详情页: {source_url}")

    results = result.get("results")
    if isinstance(results, list) and results:
        lines.append("")
        lines.append("频道发送结果:")
        for index, item in enumerate(results, start=1):
            if not isinstance(item, dict):
                lines.append(f"{index}. raw: {item}")
                continue

            chat_id = item.get("chat_id", "unknown")
            if item.get("ok"):
                message_id = item.get("result", {}).get("message_id")
                suffix = f"，message_id={message_id}" if message_id else ""
                lines.append(f"{index}. {chat_id}: 成功{suffix}")
            else:
                raw_error = item.get("raw_error") or item.get("raw") or item.get("error") or item.get("description") or item
                lines.append(f"{index}. {chat_id}: 失败")
                lines.append(f"raw error: {compact_json(raw_error)}")

    if not result.get("ok") and "results" not in result:
        lines.append("")
        lines.append("raw error:")
        lines.append(compact_json(result))

    return limit_message("\n".join(lines))


def set_auto_publish(enabled: bool) -> str:
    """Toggle auto publishing in config.json."""
    config = load_config()
    publisher = config.setdefault("publisher", {})
    scheduler = config.setdefault("scheduler", {})
    publisher["enabled"] = enabled
    scheduler["enabled"] = enabled
    save_config(config)
    return "自动发布已开启" if enabled else "自动发布已关闭"


def set_site_url(url: str) -> str:
    """Update site_url in config.json."""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return "URL 格式错误，请使用 /set_site https://example.com"
    config = load_config()
    config["site_url"] = url
    publisher = config.setdefault("publisher", {})
    publisher["site_url"] = url
    save_config(config)
    return f"site_url 已更新:\n{url}"


def is_valid_post_time(value: str) -> bool:
    """Validate HH:MM time in 00:00-23:59 range."""
    if len(value) != 5 or value[2] != ":":
        return False
    hour, minute = value.split(":", 1)
    if not hour.isdigit() or not minute.isdigit():
        return False
    return 0 <= int(hour) <= 23 and 0 <= int(minute) <= 59


def set_post_time(value: str) -> str:
    """Update scheduler post_time in config.json."""
    value = value.strip()
    if not is_valid_post_time(value):
        return "时间格式错误，请使用 /set_time HH:MM，例如 /set_time 09:30"
    config = load_config()
    scheduler = config.setdefault("scheduler", {})
    scheduler["post_time"] = value
    save_config(config)
    return f"post_time 已更新: {value}"


def add_target_chat(chat_id: str) -> str:
    """Add a Telegram target chat ID to config.json."""
    chat_id = chat_id.strip()
    if not chat_id:
        return "请提供 chat_id，例如 /add_chat YOUR_TARGET_CHAT_ID"

    config = load_config()
    telegram = config.setdefault("telegram", {})
    target_chat_ids = [str(item) for item in telegram.get("target_chat_ids", [])]
    if chat_id not in target_chat_ids:
        target_chat_ids.append(chat_id)
    telegram["target_chat_ids"] = target_chat_ids
    telegram.pop("target_chat_id", None)
    save_config(config)
    return "当前 target_chat_ids:\n" + "\n".join(target_chat_ids)


def remove_target_chat(chat_id: str) -> str:
    """Remove a Telegram target chat ID from config.json."""
    chat_id = chat_id.strip()
    if not chat_id:
        return "请提供 chat_id，例如 /remove_chat YOUR_TARGET_CHAT_ID"

    config = load_config()
    telegram = config.setdefault("telegram", {})
    target_chat_ids = [str(item) for item in telegram.get("target_chat_ids", [])]
    target_chat_ids = [item for item in target_chat_ids if item != chat_id]
    telegram["target_chat_ids"] = target_chat_ids
    save_config(config)
    if target_chat_ids:
        return "当前 target_chat_ids:\n" + "\n".join(target_chat_ids)
    return "当前 target_chat_ids: []"


def format_status() -> str:
    """Format current system status."""
    config = load_config()
    return "\n".join(
        [
            "Bot 状态: 运行中",
            f"自动发布: {'开启' if get_auto_enabled(config) else '关闭'}",
            f"发布时间: {get_post_time(config) or '未配置'}",
            f"目标频道数量: {len(get_target_chat_ids(config))}",
            f"最近一次执行时间: {get_last_run_date(config) or '暂无'}",
            f"最近一次执行结果: {get_last_run_result(config) or '暂无'}",
        ]
    )


def format_panel_text() -> str:
    """Format panel text with live status."""
    config = load_config()
    tips = missing_config_tips(config)
    lines = [
        "发布控制面板",
        f"auto_enabled: {get_auto_enabled(config)}",
        f"post_time: {get_post_time(config) or '未配置'}",
        f"target_chat_ids: {len(get_target_chat_ids(config))} 个",
    ]
    if tips:
        lines.append("")
        lines.append("需要补齐:")
        lines.extend(tips)
    return "\n".join(lines)


def format_test_image_result(result: dict[str, Any]) -> str:
    """Format image scraping test result."""
    if not result.get("ok"):
        return compact_json(result)
    return "\n".join(
        [
            f"游戏: {result.get('game_name', '')}",
            f"找到详情页: {result.get('found_detail')}",
            f"详情页: {result.get('detail_url') or '无'}",
            f"图片数量: {result.get('image_count', 0)}",
            f"第一张图片: {result.get('first_image') or '无'}",
        ]
    )


def help_text() -> str:
    """Return command help text."""
    return "\n".join(
        [
            "可用指令:",
            "/start - 启动面板",
            "/panel - 打开控制面板并刷新状态",
            "/postnews - 自动发布最新未发布游戏",
            "/postnews 青楼大掌柜 - 发布指定游戏",
            "/poststatus - 查看系统状态",
            "/settings - 查看当前配置",
            "/posted - 查看最近 20 个已发记录",
            "/add_chat YOUR_TARGET_CHAT_ID - 添加频道/群组",
            "/remove_chat YOUR_TARGET_CHAT_ID - 删除频道/群组",
            "/set_site https://h5.game-app543.com/game - 修改网站",
            "/set_time 09:30 - 修改发布时间",
            "/test_image 青楼大掌柜 - 测试抓图，不发布",
            "/test_auto_post 青楼大掌柜 - 测试自动发布指定游戏，会发到频道",
            "/auto_on - 开启自动发布",
            "/auto_off - 关闭自动发布",
            "/help - 查看帮助",
        ]
    )


def handle_action(
    action: str,
    chat_id: int | str,
    message: dict[str, Any] | None = None,
) -> None:
    """Handle both command actions and inline button actions."""
    argument = get_action_argument(message)

    if action == "start":
        send_message(chat_id, "欢迎使用 Telegram 发布控制面板。发送 /panel 打开控制面板。")
        return

    if action == "panel":
        send_panel(chat_id)
        return

    if action == "post_now":
        game_name = argument or None
        if game_name:
            print(f"Manual game from command: {game_name}")
        send_message(chat_id, "正在执行发布，请稍候...")
        try:
            result = run_postnews_once(game_name=game_name)
        except Exception as error:
            result = {
                "ok": False,
                "message": "❌ 发布流程异常",
                "raw_error": str(error),
            }
        send_message(chat_id, format_publish_result(result))
        return

    if action == "status":
        send_message(chat_id, format_status())
        return

    if action == "settings":
        send_message(chat_id, format_settings(load_config()))
        return

    if action == "posted":
        posted_log = load_json(POSTED_LOG_PATH, [])
        send_message(chat_id, format_posted_log(posted_log))
        return

    if action == "auto_on":
        send_message(chat_id, set_auto_publish(True))
        send_panel(chat_id)
        return

    if action == "auto_off":
        send_message(chat_id, set_auto_publish(False))
        send_panel(chat_id)
        return

    if action == "add_chat":
        send_message(chat_id, add_target_chat(argument))
        send_panel(chat_id)
        return

    if action == "remove_chat":
        send_message(chat_id, remove_target_chat(argument))
        send_panel(chat_id)
        return

    if action == "set_site":
        send_message(chat_id, set_site_url(argument))
        send_panel(chat_id)
        return

    if action == "set_time":
        send_message(chat_id, set_post_time(argument))
        send_panel(chat_id)
        return

    if action == "test_image":
        if not argument:
            send_message(chat_id, "请提供游戏名，例如 /test_image 青楼大掌柜")
            return
        send_message(chat_id, "正在测试抓图，请稍候...")
        try:
            result = test_postnews_image(argument)
        except Exception as error:
            result = {
                "ok": False,
                "message": "❌ 测试抓图异常",
                "raw_error": str(error),
            }
        send_message(chat_id, format_test_image_result(result))
        return

    if action == "test_auto_post":
        if not argument:
            send_message(chat_id, "请提供游戏名，例如 /test_auto_post 青楼大掌柜")
            return
        print(f"Test auto post game from command: {argument}")
        send_message(chat_id, "正在测试自动发布流程，请稍候...")
        try:
            result = run_postnews_once(game_name=argument)
        except Exception as error:
            result = {
                "ok": False,
                "message": "❌ 测试自动发布异常",
                "raw_error": str(error),
            }
        send_message(chat_id, format_publish_result(result))
        return

    if action == "help":
        send_message(chat_id, help_text())
        return

    send_message(chat_id, "未知操作，请发送 /panel 打开控制面板。")


def get_action_argument(message: dict[str, Any] | None) -> str:
    """Read command arguments from message text."""
    if not message:
        return ""

    text = message.get("text", "")
    if not text or not text.strip().startswith("/"):
        return ""

    parts = text.strip().split(maxsplit=1)
    if len(parts) < 2:
        return ""
    return parts[1].strip()


def parse_command(text: str) -> str | None:
    """Parse a Telegram command into an internal action."""
    if not text:
        return None

    parts = text.strip().split()
    if not parts:
        return None

    command = parts[0].split("@")[0]
    return COMMAND_ACTIONS.get(command)


def handle_message(message: dict[str, Any]) -> None:
    """Handle incoming Telegram text messages."""
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = message.get("text", "")
    if chat_id is None or not text:
        return

    if text.strip().lower() in {"panel", "面板", "控制面板"}:
        send_panel(chat_id)
        return

    action = parse_command(text)
    if action:
        handle_action(action, chat_id, message)
    else:
        send_message(chat_id, "请发送 /panel 或 /help")


def handle_callback_query(callback_query: dict[str, Any]) -> None:
    """Handle inline keyboard callback queries."""
    callback_query_id = callback_query.get("id")
    message = callback_query.get("message", {})
    chat_id = message.get("chat", {}).get("id")
    action = callback_query.get("data", "")

    if callback_query_id:
        answer_callback_query(callback_query_id)
    if chat_id is not None and action:
        handle_action(action, chat_id, message)


def process_update(update: dict[str, Any]) -> None:
    """Route a Telegram update to the correct handler."""
    if "callback_query" in update:
        handle_callback_query(update["callback_query"])
        return

    if "message" in update:
        handle_message(update["message"])


def get_updates(offset: int | None = None) -> list[dict[str, Any]]:
    """Fetch updates using Telegram long polling."""
    payload: dict[str, Any] = {
        "timeout": 25,
        "allowed_updates": ["message", "callback_query"],
    }
    if offset is not None:
        payload["offset"] = offset
    response = telegram_api("getUpdates", payload)
    return response.get("result", [])


def start_bot() -> None:
    """Start the Telegram control panel bot with long polling."""
    offset = None
    while True:
        try:
            updates = get_updates(offset)
            for update in updates:
                offset = update["update_id"] + 1
                process_update(update)
        except urllib.error.URLError as error:
            print(f"Telegram network error: {error}")
            time.sleep(5)
        except Exception as error:
            print(f"Telegram bot error: {error}")
            time.sleep(2)


def start_scheduler_thread() -> None:
    """Start the scheduler in a daemon thread."""
    thread = threading.Thread(target=start_scheduler, name="postnews-scheduler", daemon=True)
    thread.start()


def main() -> None:
    """Application entrypoint for the Telegram panel bot."""
    global API_BASE, BOT_TOKEN

    BOT_TOKEN = load_bot_token()
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        raise RuntimeError("请先在 data/config.json 或 TELEGRAM_BOT_TOKEN 中配置 Telegram Bot Token。")

    API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"
    start_scheduler_thread()
    print("Telegram control panel bot started.")
    start_bot()


if __name__ == "__main__":
    main()
