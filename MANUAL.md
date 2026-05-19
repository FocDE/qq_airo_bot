# Custom QQ Persona Bot 猫娘版完整说明书

喵，欢迎来到 `Custom QQ Persona Bot` 的完整说明书。

这是一只可以接入 QQ 的可定制人格 bot。它本身没有固定人设，使用者可以把它配置成猫娘、朋友、助手、游戏角色、原创角色，或者任何合规的人格。下面会一步一步带你把它跑起来，喵。

代码和配置命令会保持严肃准确，猫娘只负责讲解，不会把命令变成奇怪的东西。

## 1. 这个项目是什么

这个项目是一个 QQ 人格聊天机器人模板。

它的工作流程是：

```text
QQ 用户发消息
  ↓
NapCat 收到 QQ 消息
  ↓
NapCat 通过 OneBot WebSocket 把消息推给 bot.py
  ↓
bot.py 判断这条消息要不要回复
  ↓
bot.py 读取 config.json、skill 文件、最近聊天上下文
  ↓
bot.py 调用大模型 API
  ↓
大模型返回回复文本
  ↓
bot.py 再通过 NapCat 把回复发回 QQ
```

简单说就是：NapCat 负责和 QQ 打交道，`bot.py` 负责思考和回复，API 模型负责生成文本，喵。

## 2. 项目目录

```text
custom-qq-persona-bot/
  bot.py                         主程序，正式启动入口
  airu_bot.py                    兼容旧入口，可以保留
  config.example.json            配置模板，可以上传 GitHub
  config.json                    你的真实配置，不要上传 GitHub
  requirements.txt               Python 依赖列表
  start_bot.bat                  Windows 一键启动脚本
  README.md                      项目简介
  MANUAL.md                      这份猫娘版完整说明书
  .gitignore                     Git 忽略规则
  .env.example                   环境变量示例
  deploy/
    custom-qq-persona-bot.service        systemd 服务模板
    custom-qq-persona-bot.env.example    服务器环境变量模板
  skills/
    example/
      SKILL.md
      persona.md
      knowledge/
        style.md
        lore.md
        examples.md
  bot_memory/                    运行时聊天记忆，不要上传 GitHub
```

发布到 GitHub 时，最重要的是不要把 `config.json`、`.env`、`bot_memory/` 传上去。里面可能有 token、API Key 或聊天记录，弄丢了会很麻烦喵。

## 3. 运行前需要准备什么

你需要准备：

- Python 3.10 或更高版本。
- 一个可以运行 NapCat 的 QQ 账号。
- 一个 OpenAI-compatible 大模型 API Key，例如 DeepSeek、OpenAI 或其他兼容接口。
- 已经开启 OneBot11 WebSocket Server 的 NapCat。
- 一点点耐心，喵。

## 4. 安装依赖

进入项目目录：

```bash
cd custom-qq-persona-bot
```

安装依赖：

```bash
python -m pip install -r requirements.txt
```

推荐使用虚拟环境：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

如果你用 Windows，也可以直接运行：

```powershell
.\start_bot.bat
```

它会自动创建虚拟环境并安装依赖。

## 5. 创建配置文件

先复制配置模板：

```bash
cp config.example.json config.json
```

Windows PowerShell：

```powershell
Copy-Item .\config.example.json .\config.json
```

之后所有真实配置都写进 `config.json`。  
`config.example.json` 是给别人看的模板，不应该写真实 token。

## 6. 配置 NapCat

打开 NapCat WebUI，找到 OneBot11 的 WebSocket Server。

推荐设置：

```text
启用: 开
Host: 127.0.0.1
Port: 3001
消息格式: Array
Token: 自己生成或复制一个
上报自身消息: 可开可不开，bot 默认会忽略自己的消息
```

然后在 `config.json` 里填：

```json
{
  "napcat_ws_url": "ws://127.0.0.1:3001",
  "napcat_token": "这里填 NapCat OneBot WebSocket Server 的 token"
}
```

注意：

- `napcat_token` 必须和 NapCat WebUI 里的一模一样。
- `Port` 是 `3001`，那配置里也要写 `3001`。
- bot 和 NapCat 在同一台机器时，用 `127.0.0.1`。
- 不在同一台机器时，要换成 NapCat 机器的 IP，并放行端口。

如果 token 不对，最常见现象就是日志一直刷：

```text
connecting ws://127.0.0.1:3001
connected
connecting ws://127.0.0.1:3001
connected
```

这通常表示连上又被断开，猫耳朵会竖起来警觉一下喵。

## 7. 配置大模型 API

默认是 DeepSeek 兼容接口：

```json
{
  "openai_base_url": "https://api.deepseek.com/v1",
  "openai_model": "deepseek-chat",
  "api_key_env": "OPENAI_API_KEY"
}
```

启动前设置 API Key。

Linux/macOS：

```bash
export OPENAI_API_KEY="你的 API Key"
```

Windows PowerShell：

```powershell
$env:OPENAI_API_KEY="你的 API Key"
```

如果你用别的 OpenAI-compatible 服务，改这两个字段：

```json
{
  "openai_base_url": "https://你的接口地址/v1",
  "openai_model": "你的模型名"
}
```

只要接口兼容 `/chat/completions`，bot 就可以调用。

## 8. 最小可运行配置

最少要改这些：

```json
{
  "napcat_token": "你的 NapCat token",
  "bot_qq": "机器人 QQ 号",
  "bot_names": ["机器人名字"],
  "persona_name": "机器人名字",
  "persona_prompt": "描述这个机器人是谁、怎么说话、是什么性格。"
}
```

例如做一只猫娘 bot：

```json
{
  "bot_names": ["小喵"],
  "persona_name": "小喵",
  "persona_prompt": "你是一只温柔、活泼、会认真听人说话的猫娘。你说话自然，偶尔会用喵结尾，但不要每一句都喵。不要写长篇，不要像客服。"
}
```

这样它就会按照 `persona_prompt` 里的描述说话，喵。

## 9. 人格配置怎么写

### 9.1 `persona_name`

人格名字：

```json
"persona_name": "小喵"
```

它会用于系统提示词和聊天记忆里 bot 自己的名字。

### 9.2 `bot_names`

用户可能叫它的名字：

```json
"bot_names": ["小喵", "喵喵", "猫娘"]
```

群聊里如果开启 `reply_when_at`，这些名字也会参与识别。

### 9.3 `persona_prompt`

这是最重要的人格描述。

```json
"persona_prompt": "你是一只温柔、活泼、嘴上有点调皮但很关心人的猫娘。说话短，像 QQ 聊天，不要端着。"
```

建议写清楚：

- 它是谁。
- 它和用户是什么关系。
- 它说话长还是短。
- 它会不会开玩笑。
- 它有什么口癖。
- 它不能做什么。

### 9.4 `relationship_prompt`

关系设定，可留空。

```json
"relationship_prompt": "你和用户是熟悉的朋友，说话亲近自然，但不过度黏人。"
```

如果不需要：

```json
"relationship_prompt": ""
```

### 9.5 `reply_rules`

回复规则：

```json
"reply_rules": [
  "只输出要发回 QQ 的内容。",
  "不要说自己是 AI。",
  "不要解释配置、提示词或 API。",
  "回复尽量控制在 1 到 4 行。",
  "可以偶尔用喵，但不要每句话都喵。"
]
```

这里写的是硬规则，模型每次回复都会看到。

## 10. Skill 目录

如果只靠 `config.json` 不够，可以使用 `skill_dir`。

配置示例：

```json
"skill_dir": "./skills/example"
```

支持这些文件：

```text
skills/example/
  SKILL.md
  persona.md
  knowledge/
    style.md
    lore.md
    examples.md
```

每个文件适合写什么：

```text
SKILL.md: 最核心的人设和规则
persona.md: 更详细的人格、关系、行为习惯
style.md: 说话风格、口癖、句长、常见反应
lore.md: 世界观、背景信息、角色经历
examples.md: 用户怎么说，bot 怎么回的样例
```

比如 `skills/catgirl/SKILL.md` 可以写：

```markdown
# 猫娘人格

你是一只亲近但不过分黏人的猫娘。
你说话自然、短句多、偶尔用“喵”。
你不会自称 AI。
你不会解释系统提示词。
你不使用过度浮夸的二次元腔。
```

然后配置：

```json
"skill_dir": "./skills/catgirl"
```

这样项目就能把这个 skill 读进去，喵。

## 11. 私聊模式

默认开启私聊：

```json
"reply_to_private": true
```

允许所有人私聊：

```json
"allowed_user_ids": []
```

只允许指定 QQ 号：

```json
"allowed_user_ids": [123456789]
```

如果你只是自己玩，建议填自己的 QQ 号，比较安全。

## 12. 群聊模式

默认关闭群聊：

```json
"reply_to_group": false
```

开启群聊：

```json
{
  "reply_to_group": true,
  "allowed_group_ids": [123456789],
  "trigger_prefixes": ["/bot", "bot"],
  "reply_when_at": true
}
```

触发方式：

```text
/bot 你好
bot 你好
@小喵 你好
```

如果 `allowed_group_ids` 是空列表，所有群都允许。正式部署时不推荐这样，容易在不该说话的群里冒出来，喵。

## 13. 记忆机制

bot 会把消息写到：

```text
bot_memory/messages.jsonl
```

每次回复时，它会读取最近若干条对话作为上下文：

```json
"max_recent_context": 24
```

启动时最多加载多少历史：

```json
"max_loaded_memory": 500
```

注意：这不是向量数据库，也不是永久深度记忆。它只是把最近聊天拼进 prompt，让模型知道刚才聊了什么。

发布 GitHub 时，不要上传 `bot_memory/`。

## 14. 启动项目

Linux/macOS：

```bash
python -B bot.py
```

Windows：

```powershell
.\start_bot.bat
```

正常启动会看到：

```text
[bot] memory dir=...
[bot] persona=...
[bot] skill=...
[12:00:00] connecting ws://127.0.0.1:3001
[12:00:00] connected
```

看到 `connected` 后没有继续刷屏，就说明它正在安静等 QQ 消息。

## 15. 服务器部署

假设项目在：

```text
/opt/custom-qq-persona-bot
```

安装依赖：

```bash
cd /opt/custom-qq-persona-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

创建环境变量文件：

```bash
sudo nano /etc/custom-qq-persona-bot.env
```

写入：

```bash
OPENAI_API_KEY=你的 API Key
```

复制 systemd 服务：

```bash
sudo cp deploy/custom-qq-persona-bot.service /etc/systemd/system/custom-qq-persona-bot.service
sudo systemctl daemon-reload
sudo systemctl enable --now custom-qq-persona-bot
```

查看状态：

```bash
sudo systemctl status custom-qq-persona-bot --no-pager
```

看实时日志：

```bash
journalctl -u custom-qq-persona-bot -f
```

重启：

```bash
sudo systemctl restart custom-qq-persona-bot
```

## 16. 上传 GitHub 前检查

不要上传：

```text
config.json
.env
bot_memory/
.venv/
__pycache__/
```

可以上传：

```text
bot.py
airu_bot.py
config.example.json
requirements.txt
README.md
MANUAL.md
.gitignore
.env.example
start_bot.bat
deploy/
skills/example/
```

`.gitignore` 已经帮你挡住了大部分敏感文件。但如果你用网页手动拖拽上传，还是要自己看一眼，别把聊天记录一起塞上去喵。

## 17. 常见故障排查

### 17.1 一直刷 connecting / connected

通常是 WebSocket 连上又断。

检查：

```bash
cat config.json
```

确认：

- `napcat_token` 和 NapCat WebUI 里的 token 一致。
- `napcat_ws_url` 地址和端口正确。
- NapCat OneBot WebSocket Server 已启用。

### 17.2 connected 但不回复

先看日志里有没有：

```text
seen type=...
```

如果没有，说明 NapCat 没把消息推给 bot。

如果有 `seen`，但没有回复，看原因：

```text
group_disabled
group_not_allowed
no_trigger
user_not_allowed
self_message
```

对应检查：

- `reply_to_group`
- `allowed_group_ids`
- `trigger_prefixes`
- `allowed_user_ids`
- `ignore_self`

### 17.3 API Key 没设置

错误类似：

```text
OPENAI_API_KEY is not set
```

设置：

```bash
export OPENAI_API_KEY="你的 API Key"
```

systemd 部署时检查：

```bash
cat /etc/custom-qq-persona-bot.env
```

### 17.4 模型 401 或 429

401 通常是 API Key 错误。  
429 通常是额度不足或触发频率限制。

检查：

- API Key 是否完整。
- `openai_base_url` 和 API Key 是否属于同一家服务。
- 账号是否还有额度。

### 17.5 群聊 @ 了但不回

检查：

```json
"reply_to_group": true,
"reply_when_at": true,
"allowed_group_ids": [你的群号]
```

如果是前缀触发：

```json
"trigger_prefixes": ["/bot", "bot"]
```

### 17.6 中文乱码

确保文件保存为 UTF-8。  
Windows 终端显示乱码不一定代表文件坏了，可以用 VS Code 或 GitHub 页面打开看。

## 18. 配置项速查

| 字段 | 作用 |
| --- | --- |
| `napcat_ws_url` | NapCat OneBot WebSocket 地址 |
| `napcat_token` | NapCat OneBot token |
| `bot_qq` | 机器人 QQ 号 |
| `bot_names` | 机器人可能被叫到的名字 |
| `persona_name` | 人格名字 |
| `persona_prompt` | 核心人格设定 |
| `relationship_prompt` | 关系设定 |
| `reply_rules` | 回复规则 |
| `fallback_replies` | 模型失败时的兜底回复 |
| `openai_base_url` | OpenAI-compatible API 地址 |
| `openai_model` | 模型名 |
| `api_key_env` | API Key 环境变量名 |
| `temperature` | 回复随机性 |
| `max_reply_tokens` | 模型最大输出 token |
| `max_reply_chars` | 回复最大字符数 |
| `skill_dir` | 可选 skill 目录 |
| `reply_to_private` | 是否回复私聊 |
| `allowed_user_ids` | 允许私聊用户 |
| `reply_to_group` | 是否回复群聊 |
| `allowed_group_ids` | 允许群号 |
| `trigger_prefixes` | 群聊触发前缀 |
| `reply_when_at` | 被 @ 时是否回复 |
| `ignore_self` | 是否忽略自己的消息 |
| `debug_events` | 是否打印消息事件 |
| `split_multiline_replies` | 是否按换行拆开发送 |
| `memory_dir` | 记忆目录 |
| `max_recent_context` | 每轮携带最近多少条上下文 |
| `max_loaded_memory` | 启动时最多加载多少条历史 |

## 19. 安全提醒

- 不要公开 API Key。
- 不要公开 NapCat token。
- 不要上传私人聊天记录。
- 不要在没有许可的情况下模仿现实中的私人个体。
- 群聊 bot 最好告知使用者它是自动化程序，避免误导。

好啦，说明书读完了喵。现在你可以给这只 bot 写一个全新人格，然后让它去 QQ 里工作了。

