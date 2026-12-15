import os
import sys
import time
import requests

token = os.environ["TELEGRAM_BOT_TOKEN"]
chat_id = os.environ["TELEGRAM_CHAT_ID"]
mode = sys.argv[1]
file_path = sys.argv[2]
caption = sys.argv[3] if len(sys.argv) > 3 else ""

endpoint = "sendVideo" if mode == "video" else "sendPhoto"
field = "video" if mode == "video" else "photo"

for attempt in range(1, 4):
    try:
        with open(file_path, "rb") as f:
            resp = requests.post(
                f"https://api.telegram.org/bot{token}/{endpoint}",
                data={"chat_id": chat_id, "caption": caption, "supports_streaming": True},
                files={field: f},
                timeout=180,
            )
        resp.raise_for_status()
        print(f"Sent to Telegram successfully on attempt {attempt}.")
        break
    except Exception as e:
        print(f"Telegram upload attempt {attempt} failed: {e}")
        if attempt == 3:
            raise
        time.sleep(5)
