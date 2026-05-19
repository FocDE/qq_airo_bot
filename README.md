# Custom QQ Persona Bot

A customizable QQ persona bot powered by NapCat OneBot WebSocket and any OpenAI-compatible chat completions API.

This project was cleaned up into a reusable template. The persona is intentionally blank so each deployer can define their own bot character, tone, relationship, and optional skill files.

For a complete Chinese manual, read [MANUAL.md](./MANUAL.md).

## Features

- Connects to NapCat OneBot11 WebSocket.
- Supports QQ private messages by default.
- Optional group replies with trigger prefixes or @ mentions.
- Uses OpenAI-compatible APIs such as DeepSeek, OpenAI-compatible proxies, or local gateways.
- Persona is controlled by `config.json`.
- Optional `skill_dir` for richer character instructions and examples.
- Maintains local recent conversation memory in `bot_memory/`.
- Safe for GitHub: secrets, runtime config, virtualenvs, and memory logs are ignored by `.gitignore`.

## Quick Start

1. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

2. Copy the example config:

```bash
cp config.example.json config.json
```

On Windows PowerShell:

```powershell
Copy-Item .\config.example.json .\config.json
```

3. Edit `config.json`.

At minimum, change:

```json
{
  "napcat_token": "YOUR_NAPCAT_ONEBOT_TOKEN",
  "bot_qq": "YOUR_BOT_QQ",
  "bot_names": ["YourBotName"],
  "persona_name": "YourBotName",
  "persona_prompt": "Describe how this bot should speak and behave."
}
```

4. Set your API key:

```bash
export OPENAI_API_KEY="your_api_key"
```

On Windows PowerShell:

```powershell
$env:OPENAI_API_KEY="your_api_key"
```

5. Start the bot:

```bash
python -B bot.py
```

On Windows, you can also run:

```powershell
.\start_bot.bat
```

## NapCat Settings

In NapCat WebUI, create or enable a OneBot11 WebSocket Server:

```text
Host: 127.0.0.1
Port: 3001
Message format: Array
Token: same as napcat_token in config.json
```

Then set:

```json
"napcat_ws_url": "ws://127.0.0.1:3001"
```

## Persona Configuration

The important fields are:

```json
{
  "persona_name": "CustomBot",
  "persona_prompt": "Describe the character/persona here.",
  "relationship_prompt": "Describe the relationship with users here.",
  "reply_rules": [
    "Only output the message that should be sent back.",
    "Keep replies natural for QQ chat."
  ]
}
```

Leave the persona blank or generic before publishing your fork. Users should customize it themselves.

## Optional Skill Directory

You can point `skill_dir` to a local folder:

```json
"skill_dir": "./skills/example"
```

Supported files:

```text
skills/example/
  SKILL.md
  persona.md
  knowledge/
    style.md
    lore.md
    examples.md
```

The bot loads these files into the system prompt.

## Private Message Mode

Private replies are enabled by default:

```json
"reply_to_private": true
```

Limit which users can talk to the bot:

```json
"allowed_user_ids": [123456789]
```

An empty list means all private users are allowed.

## Group Mode

Group replies are disabled by default:

```json
"reply_to_group": false
```

To enable group replies:

```json
{
  "reply_to_group": true,
  "allowed_group_ids": [123456789],
  "trigger_prefixes": ["/bot", "bot"],
  "reply_when_at": true
}
```

The bot will reply when a group message starts with a trigger prefix or mentions the bot.

## Deployment With systemd

Example service:

```ini
[Unit]
Description=Custom QQ Persona Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/custom-qq-persona-bot
EnvironmentFile=/etc/custom-qq-persona-bot.env
ExecStart=/opt/custom-qq-persona-bot/.venv/bin/python -u -B /opt/custom-qq-persona-bot/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Environment file:

```bash
OPENAI_API_KEY=your_api_key
```

## Security Notes

- Do not commit `config.json`.
- Do not commit `.env`.
- Do not commit `bot_memory/`.
- Rotate any API key or NapCat token that was ever pasted into a public place.
- Only imitate real private people with permission.
