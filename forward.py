
import os
import json
import urllib.request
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

if not items:
    raise RuntimeError("RSS feed contains no posts.")

posts = []
for item in items:
    link = item.findtext("link", "")
    title = item.findtext("title", "")
    post_id = item.findtext("guid") or link
    if post_id and link:
        posts.append((post_id, title, link))

if not posts:
    raise RuntimeError("No valid posts found.")

if not STATE.exists():
    STATE.write_text(
        json.dumps([p[0] for p in posts]),
        encoding="utf-8"
    )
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

    with urllib.request.urlopen(request, timeout=30):
        pass

    seen.add(post_id)
    STATE.write_text(
        json.dumps(sorted(seen)),
        encoding="utf-8"
    )
    print("New post forwarded.")

print("Check completed.")
