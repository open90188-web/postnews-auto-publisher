#!/usr/bin/env python3

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "data" / "config.json"
DEFAULT_SITE_URL = "https://h5.game-app543.com/game"
DEFAULT_POST_TIME = "22:30"
DEFAULT_TIMEZONE = "Asia/Taipei"


def prompt_value(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or default


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 10:
        return value[:2] + "***"
    return value[:6] + "***" + value[-4:]


def parse_chat_ids(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def build_config() -> dict[str, Any]:
    bot_token = prompt_value("Telegram Bot Token")
    target_chat_ids = parse_chat_ids(prompt_value("目标频道/群组 ID，可多个，用逗号分隔"))
    ai_api_key = prompt_value("AI API Key")
    site_url = prompt_value("目标网站 URL", DEFAULT_SITE_URL)
    post_time = prompt_value("发布时间", DEFAULT_POST_TIME)
    timezone = prompt_value("时区", DEFAULT_TIMEZONE)

    return {
        "ai_api_key": ai_api_key,
        "site_url": site_url,
        "telegram": {
            "bot_token": bot_token,
            "admin_user_ids": [],
            "target_chat_ids": target_chat_ids,
        },
        "publisher": {
            "enabled": False,
            "default_interval_minutes": 60,
            "source_urls": [],
        },
        "scheduler": {
            "enabled": False,
            "timezone": timezone,
            "post_time": post_time,
        },
        "openclaw": {
            "skill_enabled": True,
        },
        "auto_mode": "loop",
        "last_run_date": "",
        "last_run_result": "",
    }


def save_config(config: dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def print_summary(config: dict[str, Any]) -> None:
    telegram = config["telegram"]
    print("配置已写入 data/config.json")
    print(f"bot_token: {mask_secret(str(telegram.get('bot_token', '')))}")
    print(f"target_chat_ids: {telegram.get('target_chat_ids', [])}")
    print(f"ai_api_key: {mask_secret(str(config.get('ai_api_key', '')))}")
    print(f"site_url: {config.get('site_url', '')}")
    print(f"post_time: {config.get('scheduler', {}).get('post_time', '')}")
    print(f"timezone: {config.get('scheduler', {}).get('timezone', '')}")


def main() -> None:
    config = build_config()
    save_config(config)
    print_summary(config)


if __name__ == "__main__":
    main()
