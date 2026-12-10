#!/usr/bin/env python3
"""Telegram vault uploader — runs ON chacha-vm so the bot token never leaves the server.
Usage: telegram-vault.py <file> [<file>...]
Reads BOT_TOKEN from ~/job-tracker-bot/.env and chat id from ~/cdn/telegram-chat.txt
(a public channel @username where @milari86_bot is admin, or a numeric chat id).
Prints JSON lines: {"file": ..., "file_id": ..., "message_id": ...}
"""
import os, sys, json, urllib.request, uuid

def load_token():
    env = {}
    for line in open(os.path.expanduser("~/job-tracker-bot/.env")):
        if "=" in line:
            k, v = line.strip().split("=", 1); env[k] = v
    return env.get("BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN")

def send_document(token, chat_id, path):
    boundary = uuid.uuid4().hex
    data = open(path, "rb").read()
    name = os.path.basename(path)
    body = b""
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{chat_id}\r\n".encode()
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\nRBS CDN vault: {name}\r\n".encode()
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"{name}\"\r\nContent-Type: application/octet-stream\r\n\r\n".encode()
    body += data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendDocument", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    return json.load(urllib.request.urlopen(req, timeout=120))

def main():
    token = load_token()
    chat_file = os.path.expanduser("~/cdn/telegram-chat.txt")
    if not os.path.exists(chat_file):
        print(json.dumps({"error": "missing ~/cdn/telegram-chat.txt — create a Telegram channel, add @milari86_bot as admin, save @username or chat id there"})); sys.exit(2)
    chat_id = open(chat_file).read().strip()
    for path in sys.argv[1:]:
        r = send_document(token, chat_id, path)
        if r.get("ok"):
            doc = r["result"].get("document") or {}
            print(json.dumps({"file": os.path.basename(path), "file_id": doc.get("file_id"), "message_id": r["result"].get("message_id")}))
        else:
            print(json.dumps({"file": os.path.basename(path), "error": r.get("description")}))

if __name__ == "__main__":
    main()
