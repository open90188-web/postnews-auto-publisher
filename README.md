# 🚀 Postnews Auto Publisher
<img width="1536" height="1024" alt="cover" src="https://github.com/user-attachments/assets/98f37607-7716-4490-b61b-cdb70edb861d" />

> Telegram 自动发文系统
> 自动抓取游戏内容 + AI 生成文案 + 定时发布
> Packaged as an OpenClaw Skill


---

## ✨ What is this?

Postnews Auto Publisher is an automation tool that:

* 🔍 Scrapes game content from websites
* ✍️ Generates Chinese marketing copy using AI
* 📤 Publishes automatically to Telegram channels
* ⏰ Supports scheduled and loop posting

👉 Built for **Telegram growth / game operations / content automation**

---

## ⚡ Quick Start（强烈推荐）

```bash
bash install.sh
python3 init_config.py
bash start.sh
```

👉 3步即可跑起来

---

## ✨ Features

* ✅ Telegram control panel (inline buttons)
* ✅ Manual publishing `/postnews 游戏名`
* ✅ Scheduled auto publishing
* ✅ Loop mode（自动循环内容）
* ✅ AI-generated copywriting
* ✅ Multi-channel support
* ✅ OpenClaw Skill integration

---

## 🤖 Telegram Commands

* `/panel`
* `/postnews`
* `/postnews 游戏名`
* `/poststatus`
* `/settings`
* `/posted`
* `/test_image 游戏名`
* `/auto_on`
* `/auto_off`

---

## 🧩 中文说明

### 🚀 项目用途

这是一个**自动化运营工具**：

* 自动抓游戏内容
* 自动写文案（AI）
* 自动发 Telegram
* 支持定时 / 自动循环

👉 适用于：

* 游戏运营
* TG频道运营
* AI内容分发

---

## ⚙️ 一键部署

```bash
bash install.sh
python3 init_config.py
bash start.sh
```

---

## ⚙️ Configure

```bash
cp data/config.example.json data/config.json
```

填写：

* `telegram.bot_token`
* `telegram.target_chat_ids`
* `ai_api_key`
* `scheduler.post_time`

---

## 🔄 Auto Mode

| 模式     | 行为   |
| ------ | ---- |
| strict | 发完停止 |
| loop   | 自动循环 |

---

## 🧠 OpenClaw Skill

```bash
openclaw run postnews_auto_publisher '{"action":"postnews"}'
openclaw run postnews_auto_publisher '{"action":"status"}'
```

---

## 🔐 Security Notice

本项目不包含任何敏感信息：

* ❌ Bot Token
* ❌ API Key
* ❌ Chat ID

⚠️ 请勿上传 `data/config.json`

---

## 📁 Structure

```
post/
├── bot/
├── core/
├── scheduler/
├── skill/
├── data/
```

---

## 🚀 Use Cases

* Telegram 自动发文
* 游戏内容运营
* AI 自动内容分发
* 多频道增长

---

## ⭐ Support

If this helps you:

👉 Star ⭐ this repo

---

## 📄 License

MIT
