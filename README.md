# Postnews Auto Publisher

Telegram panel + game content harvester + auto publisher, packaged as an OpenClaw Skill.

## Features

- Telegram control panel with inline buttons
- Manual publishing with `/postnews 游戏名`
- Scheduled auto publishing
- Loop mode for daily content when every game has already been posted
- OpenClaw Skill entrypoint in `skill/main.py`

## Install

```bash
pip install -r requirements.txt
python3 -m playwright install chromium
```

If your Playwright runtime uses Firefox, install it as well:

```bash
python3 -m playwright install firefox
```

## 一键部署

安装：

```bash
bash install.sh
```

初始化配置：

```bash
python3 init_config.py
```

启动：

```bash
bash start.sh
```

查看状态：

```bash
bash status.sh
```

停止：

```bash
bash stop.sh
```

## Configure

Copy the example config and fill in your own values:

```bash
cp data/config.example.json data/config.json
```

Edit `data/config.json`:

- `telegram.bot_token`: Telegram Bot Token
- `telegram.admin_user_ids`: admin user IDs for system notifications
- `telegram.target_chat_ids`: channels/groups that receive published game posts
- `ai_api_key`: AI API key used by the content generator
- `site_url`: game listing site
- `scheduler.enabled`: enable or disable auto publishing
- `scheduler.post_time`: daily publish time, `HH:MM`
- `scheduler.timezone`: timezone, for example `Asia/Taipei`
- `auto_mode`: `strict` or `loop`

First use requirements:

- You must fill in your own `telegram.bot_token`.
- You must fill in your own `telegram.target_chat_ids`.
- You must fill in your own `ai_api_key`.
- Do not upload your own `data/config.json` to a public repository.

Do not put Bot Token, AI API Key, or chat IDs in `skill/skill.json`.

## Start Telegram Panel

```bash
python3 bot/tg_panel_bot.py
```

Useful Telegram commands:

- `/panel`
- `/postnews 青楼大掌柜`
- `/poststatus`
- `/settings`
- `/posted`
- `/test_image 青楼大掌柜`
- `/auto_on`
- `/auto_off`

## OpenClaw Skill Usage

Run actions through the packaged skill:

```bash
openclaw run postnews_auto_publisher '{"action":"postnews","game_name":"青楼大掌柜"}'
openclaw run postnews_auto_publisher '{"action":"status"}'
openclaw run postnews_auto_publisher '{"action":"test_image","game_name":"青楼大掌柜"}'
```

Additional examples:

```bash
openclaw run postnews_auto_publisher '{"action":"auto_on"}'
openclaw run postnews_auto_publisher '{"action":"set_time","post_time":"22:30"}'
openclaw run postnews_auto_publisher '{"action":"set_site","site_url":"https://h5.game-app543.com/game"}'
openclaw run postnews_auto_publisher '{"action":"add_chat","chat_id":"YOUR_TARGET_CHAT_ID"}'
```

## Share

To share this Skill with another user:

1. Share the project directory without `data/config.json` if it contains real secrets.
2. Include `data/config.example.json`.
3. The receiver installs dependencies, copies the example config, fills in their own secrets, then runs the Telegram panel or OpenClaw commands.
4. Do not upload your own `data/config.json` to a public repository.

Recommended files to share:

- `bot/`
- `core/`
- `scheduler/`
- `skill/`
- `data/config.example.json`
- `data/posted_log.json`
- `requirements.txt`
- `README.md`
