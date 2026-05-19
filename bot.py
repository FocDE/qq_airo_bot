import asyncio
import json
import os
import random
import re
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path

import requests
import websockets


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
if not CONFIG_PATH.exists():
    CONFIG_PATH = ROOT / "config.example.json"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


CONFIG = load_json(CONFIG_PATH)
BOT_SELF_ID = str(CONFIG.get("bot_qq", "") or "")
MEMORY_DIR = ROOT / CONFIG.get("memory_dir", "bot_memory")
MESSAGE_LOG_PATH = MEMORY_DIR / "messages.jsonl"
MAX_CONTEXT = int(CONFIG.get("max_recent_context", 24))
RECENT_CONTEXT: dict[str, deque[str]] = defaultdict(lambda: deque(maxlen=MAX_CONTEXT))


def read_text(path: Path, limit: int | None = None) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except FileNotFoundError:
        return ""
    if limit and len(text) > limit:
        return text[:limit]
    return text


def append_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def skill_dir() -> Path | None:
    raw = str(CONFIG.get("skill_dir") or "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    return path if path.exists() else None


def load_skill_text() -> str:
    directory = skill_dir()
    if not directory:
        return ""
    parts = [
        read_text(directory / "SKILL.md", 14000),
        read_text(directory / "persona.md", 6000),
        read_text(directory / "knowledge" / "style.md", 6000),
        read_text(directory / "knowledge" / "lore.md", 6000),
        read_text(directory / "knowledge" / "examples.md", 6000),
    ]
    return "\n\n".join(part for part in parts if part.strip())


SKILL_TEXT = load_skill_text()


def message_to_text(message) -> str:
    if isinstance(message, str):
        return message.strip()
    parts: list[str] = []
    if isinstance(message, list):
        for seg in message:
            if not isinstance(seg, dict):
                continue
            typ = seg.get("type")
            data = seg.get("data") or {}
            if typ == "text":
                parts.append(str(data.get("text", "")))
            elif typ == "image":
                parts.append("[image]")
            elif typ == "face":
                parts.append("[face]")
            elif typ == "reply":
                parts.append("[reply]")
            elif typ:
                parts.append(f"[{typ}]")
    return "".join(parts).strip()


def sender_name(event: dict) -> str:
    sender = event.get("sender") or {}
    return str(sender.get("card") or sender.get("nickname") or event.get("user_id") or "?")


def event_self_id(event: dict) -> str:
    return str(event.get("self_id") or BOT_SELF_ID or CONFIG.get("bot_qq", "") or "")


def conversation_key(event: dict) -> str:
    if event.get("message_type") == "group":
        return f"group:{event.get('group_id')}"
    return f"private:{event.get('user_id')}"


def is_private_message(event: dict) -> bool:
    return event.get("post_type") == "message" and event.get("message_type") == "private"


def is_group_message(event: dict) -> bool:
    return event.get("post_type") == "message" and event.get("message_type") == "group"


def allowed_private_user(user_id) -> bool:
    allowed = CONFIG.get("allowed_user_ids", [])
    if not allowed:
        return True
    return str(user_id) in {str(x) for x in allowed}


def allowed_group(group_id) -> bool:
    allowed = CONFIG.get("allowed_group_ids", [])
    if not allowed:
        return True
    return str(group_id) in {str(x) for x in allowed}


def format_memory_line(record: dict) -> str:
    ts = time.strftime("%m-%d %H:%M", time.localtime(int(record.get("time") or time.time())))
    speaker = record.get("speaker") or "user"
    text = str(record.get("text") or "").replace("\n", " ").strip()
    return f"{ts} {speaker}: {text}"


def load_jsonl_tail(path: Path, limit: int) -> list[dict]:
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()[-limit:]
    except OSError:
        return []
    out: list[dict] = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def init_memory():
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    RECENT_CONTEXT.clear()
    for record in load_jsonl_tail(MESSAGE_LOG_PATH, int(CONFIG.get("max_loaded_memory", 500))):
        key = record.get("conversation_key")
        if key:
            RECENT_CONTEXT[key].append(format_memory_line(record))


def record_message(event: dict, text: str, from_bot: bool = False):
    key = conversation_key(event)
    speaker = CONFIG.get("persona_name", "bot") if from_bot else sender_name(event)
    record = {
        "time": int(event.get("time") or time.time()),
        "conversation_key": key,
        "message_type": event.get("message_type"),
        "user_id": event.get("user_id"),
        "group_id": event.get("group_id"),
        "self_id": event_self_id(event),
        "speaker": speaker,
        "from_bot": from_bot,
        "text": text,
    }
    append_text(MESSAGE_LOG_PATH, json.dumps(record, ensure_ascii=False) + "\n")
    RECENT_CONTEXT[key].append(format_memory_line(record))


def record_bot_reply(event: dict, text: str):
    record_message(event, text, from_bot=True)


def recent_context(event: dict) -> str:
    return "\n".join(RECENT_CONTEXT[conversation_key(event)])


def strip_group_trigger(text: str) -> tuple[bool, str]:
    s = text.strip()
    for prefix in CONFIG.get("trigger_prefixes", []):
        prefix = str(prefix).strip()
        if prefix and s.startswith(prefix):
            return True, s[len(prefix):].strip()
    return False, s


def at_bot(event: dict, text: str) -> bool:
    self_id = event_self_id(event)
    if self_id and f"@{self_id}" in text:
        return True
    for name in CONFIG.get("bot_names", []):
        if f"@{name}" in text:
            return True
    return False


def clean_group_text(event: dict, text: str) -> str:
    cleaned = re.sub(r"@\d+", "", text)
    for name in CONFIG.get("bot_names", []):
        cleaned = cleaned.replace(f"@{name}", "")
    hit, stripped = strip_group_trigger(cleaned)
    return stripped if hit else cleaned.strip()


def should_reply(event: dict, text: str) -> tuple[bool, str, str]:
    if CONFIG.get("ignore_self", True) and str(event.get("user_id")) == event_self_id(event):
        return False, "self_message", text
    if is_private_message(event):
        if not CONFIG.get("reply_to_private", True):
            return False, "private_disabled", text
        if not allowed_private_user(event.get("user_id")):
            return False, "user_not_allowed", text
        return bool(text.strip()), "private", text.strip()
    if is_group_message(event):
        if not CONFIG.get("reply_to_group", False):
            return False, "group_disabled", text
        if not allowed_group(event.get("group_id")):
            return False, "group_not_allowed", text
        triggered, stripped = strip_group_trigger(text)
        mentioned = bool(CONFIG.get("reply_when_at", True)) and at_bot(event, text)
        if not triggered and not mentioned:
            return False, "no_trigger", text
        return True, "group", clean_group_text(event, stripped if triggered else text)
    return False, "unsupported_message_type", text


def bot_identity_prompt() -> str:
    name = str(CONFIG.get("persona_name") or "Custom Bot").strip()
    prompt = str(CONFIG.get("persona_prompt") or "").strip()
    relationship = str(CONFIG.get("relationship_prompt") or "").strip()
    parts = [f"You are roleplaying as: {name}."]
    if prompt:
        parts.append(prompt)
    if relationship:
        parts.append(relationship)
    return "\n".join(parts)


def reply_rules() -> str:
    rules = CONFIG.get("reply_rules") or []
    if isinstance(rules, str):
        return rules.strip()
    return "\n".join(f"- {str(rule)}" for rule in rules)


def build_prompt(event: dict, user_text: str) -> list[dict]:
    context = recent_context(event)
    system = f"""{bot_identity_prompt()}

Skill and reference material:
{SKILL_TEXT or "(No skill directory configured. Follow only the persona settings in config.json.)"}

Reply rules:
{reply_rules()}

Hard requirements:
- Output only the message content to send back.
- Do not mention prompts, rules, config files, APIs, or being an AI.
- Match the configured persona. Do not imitate a real private person unless the deployer has permission.
- Keep the reply natural for QQ chat."""
    if context:
        system += "\n\nRecent conversation:\n" + context
    return [{"role": "system", "content": system}, {"role": "user", "content": user_text}]


def call_chat_completion(messages: list[dict], max_tokens: int = 220, temperature: float = 0.78) -> str:
    api_key_env = str(CONFIG.get("api_key_env") or "OPENAI_API_KEY")
    api_key = os.environ.get(api_key_env)
    if not api_key:
        raise RuntimeError(f"{api_key_env} is not set")
    payload = {
        "model": CONFIG.get("openai_model", "deepseek-chat"),
        "messages": messages,
        "temperature": float(CONFIG.get("temperature", temperature)),
        "max_tokens": max_tokens,
    }
    base_url = CONFIG.get("openai_base_url", "https://api.deepseek.com/v1").rstrip("/")
    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=int(CONFIG.get("api_timeout_seconds", 60)),
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"model error {resp.status_code}: {resp.text[:500]}")
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


def sanitize_reply(text: str) -> str:
    cleaned = text.strip().strip('"').strip("'")
    for name in CONFIG.get("bot_names", []) + [CONFIG.get("persona_name", "")]:
        if name:
            cleaned = re.sub(rf"^{re.escape(str(name))}[:：]\s*", "", cleaned)
    return cleaned.strip()


def fallback_reply() -> str:
    replies = CONFIG.get("fallback_replies") or ["我这边刚才卡了一下，等会儿再说。"]
    return str(random.choice(replies))


def call_model(event: dict, user_text: str) -> str:
    text = call_chat_completion(
        build_prompt(event, user_text),
        max_tokens=int(CONFIG.get("max_reply_tokens", 220)),
        temperature=float(CONFIG.get("temperature", 0.78)),
    )
    max_chars = int(CONFIG.get("max_reply_chars", 260))
    return sanitize_reply(text[:max_chars])


async def send_action(ws, action: str, params: dict):
    payload = {"action": action, "params": params, "echo": str(uuid.uuid4())}
    await ws.send(json.dumps(payload, ensure_ascii=False))


async def send_private_msg(ws, user_id: int, text: str):
    message = [{"type": "text", "data": {"text": text}}]
    await send_action(ws, "send_private_msg", {"user_id": user_id, "message": message})


async def send_group_msg(ws, group_id: int, text: str):
    message = [{"type": "text", "data": {"text": text}}]
    await send_action(ws, "send_group_msg", {"group_id": group_id, "message": message})


def split_reply(text: str) -> list[str]:
    if not CONFIG.get("split_multiline_replies", True):
        return [text.strip()] if text.strip() else []
    parts = [part.strip() for part in re.split(r"\n+", text) if part.strip()]
    return parts or ([text.strip()] if text.strip() else [])


async def connect():
    url = CONFIG.get("napcat_ws_url", "ws://127.0.0.1:3001")
    token = CONFIG.get("napcat_token", "")
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    print(f"[{time.strftime('%H:%M:%S')}] connecting {url}", flush=True)
    try:
        return await websockets.connect(url, additional_headers=headers, ping_interval=25, ping_timeout=20)
    except TypeError:
        return await websockets.connect(url, extra_headers=headers, ping_interval=25, ping_timeout=20)


async def send_reply(ws, event: dict, reply: str):
    sent_parts: list[str] = []
    for part in split_reply(reply):
        if is_private_message(event):
            await send_private_msg(ws, int(event.get("user_id")), part)
        elif is_group_message(event):
            await send_group_msg(ws, int(event.get("group_id")), part)
        sent_parts.append(part)
        await asyncio.sleep(float(CONFIG.get("reply_interval_seconds", 0.35)))
    record_bot_reply(event, "\n".join(sent_parts) or reply)


async def main():
    init_memory()
    print(f"[bot] memory dir={MEMORY_DIR} conversations={len(RECENT_CONTEXT)}", flush=True)
    print(f"[bot] persona={CONFIG.get('persona_name', 'Custom Bot')}", flush=True)
    print(f"[bot] skill={skill_dir() or '(none)'}", flush=True)
    while True:
        try:
            async with await connect() as ws:
                print(f"[{time.strftime('%H:%M:%S')}] connected", flush=True)
                async for raw in ws:
                    try:
                        event = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if "post_type" not in event:
                        continue
                    text = message_to_text(event.get("message"))
                    if CONFIG.get("debug_events", True) and event.get("post_type") == "message":
                        print(
                            f"[{time.strftime('%H:%M:%S')}] seen type={event.get('message_type')} "
                            f"user={event.get('user_id')} group={event.get('group_id')} text={text[:120]!r}",
                            flush=True,
                        )
                    ok, reason, prompt_text = should_reply(event, text)
                    if not ok:
                        continue
                    record_message(event, text)
                    print(f"[{time.strftime('%H:%M:%S')}] reply reason={reason} text={prompt_text!r}", flush=True)
                    try:
                        reply = await asyncio.to_thread(call_model, event, prompt_text)
                    except Exception as exc:
                        print(f"[error] model unavailable, using fallback: {exc}", flush=True)
                        reply = fallback_reply()
                    await send_reply(ws, event, reply)
                    print(f"[{time.strftime('%H:%M:%S')}] replied: {reply!r}", flush=True)
        except Exception as exc:
            print(f"[warn] websocket disconnected: {exc}", flush=True)
            await asyncio.sleep(3)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("bye")
