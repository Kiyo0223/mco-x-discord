
import os
import json
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

RSS_URL = "https://fxtwitter.com/MilkChocoJapan/feed.xml"
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"]
STATE = Path("seen_posts.json")

request = urllib.request.Request(
    RSS_URL,
    headers={"User-Agent": "MCO-Notification/1.0"}
)

with urllib.request.urlopen(request, timeout=30) as response:
    root = ET.fromstring(response.read())

items = root.findall("./channel/item")

posts = []
for item in items:
    link = item.findtext("link", "")
    title = item.findtext("title", "")
    post_id = item.findtext("guid") or link

    if post_id and link:
        posts.append((post_id, title, link))

if not posts:
    raise RuntimeError("No valid posts found.")

def save_history(seen):
    STATE.write_text(
        json.dumps(sorted(seen)),
        encoding="utf-8"
    )

if not STATE.exists():
    save_history({p[0] for p in posts})
    print("Initialized. Waiting for new posts.")
    exit()

seen = set(json.loads(STATE.read_text(encoding="utf-8")))

for post_id, title, link in reversed(posts):
    if post_id in seen:
        continue

    message = {
        "content": f"📢 {title[:1500]}\n{link}",
        "allowed_mentions": {"parse": []}
    }

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=json.dumps(message).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "MCO-Notification/1.0"
        },
        method="POST"
    )

    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30):
                pass
            break

        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == 4:
                raise

            data = json.loads(error.read().decode("utf-8"))
            retry_after = float(
                data.get("retry_after", error.headers.get("Retry-After", 5))
            )
            print(f"Rate limited. Waiting {retry_after} seconds.")
            time.sleep(retry_after + 1)

    seen.add(post_id)
    save_history(seen)
    print("New post forwarded.")

    time.sleep(2)

print("Check completed.")
