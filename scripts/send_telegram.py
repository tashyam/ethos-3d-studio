import os
import sys
import requests

token = os.environ["TELEGRAM_BOT_TOKEN"]
chat_id = os.environ["TELEGRAM_CHAT_ID"]
mode = sys.argv[1]
file_path = sys.argv[2]
caption = sys.argv[3] if len(sys.argv) > 3 else ""

endpoint = "sendVideo" if mode == "video" else "sendPhoto"
field = "video" if mode == "video" else "photo"

with open(file_path, "rb") as f:
    resp = requests.post(
        f"https://api.telegram.org/bot{token}/{endpoint}",
        data={"chat_id": chat_id, "caption": caption},
        files={field: f},
        timeout=180,
    )
resp.raise_for_status()
print("Sent to Telegram successfully.")
