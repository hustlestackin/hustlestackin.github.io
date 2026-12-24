#!/usr/bin/env python3
"""Generate one blog post per run from scripts/topics.txt using the free Gemini API.

Env vars:
  GEMINI_API_KEY  (required) free key from https://aistudio.google.com/apikey
  GEMINI_MODEL    (optional) default: gemini-2.5-flash
  AUTO_PUBLISH    (optional) "true" = publish immediately, otherwise saved as draft
"""
import os, re, sys, json, datetime, pathlib, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPICS = ROOT / "scripts" / "topics.txt"
POSTS = ROOT / "content" / "posts"
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

key = os.environ.get("GEMINI_API_KEY")
if not key:
    sys.exit("GEMINI_API_KEY is not set")
# Tried in order; a model Google has retired (404) falls through to the next one.
MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3-flash-preview"] if m]
auto = os.environ.get("AUTO_PUBLISH", "false").lower() == "true"

# Backup schedules fire several times a day; only the first one that runs writes an article.
_today = datetime.date.today().isoformat()
if os.environ.get("FORCE_POST") != "true" and any(POSTS.glob(f"{_today}-*.md")):
    print(f"An article for {_today} already exists. Nothing to do.")
    sys.exit(0)

lines = [l.strip() for l in TOPICS.read_text(encoding="utf-8").splitlines()]
topics = [l for l in lines if l and not l.startswith("#")]
if not topics:
    sys.exit("No topics left in scripts/topics.txt - add more!")
line = topics[0]
category, _, topic = line.partition("|")
if not topic:
    category, topic = cfg["categories"][0], line
category, topic = category.strip(), topic.strip()

if auto:
    personal = ("- Never claim you personally tested or used anything. Write from the reader's side "
                "(what to look for, what to check, what to try), not as if you have first-hand results.\n"
                "- Do NOT state specific prices, plan limits, free-credit amounts, model or version names, or eligibility rules "
                "as facts. Describe them generally and tell the reader to check the tool's official page for current terms.\n"
                "- Do NOT mention laws, regulations, government rules or statistics unless you are certain; otherwise leave them out.\n")
else:
    personal = ("- Where a real hands-on result, screenshot, price in rupees or personal experience would make the article stronger,\n"
                '  insert a clearly marked line like "[ADD YOUR OWN TEST RESULT HERE]" for the human author to fill in.\n'
                "  Never claim you personally tested anything.\n")

prompt = f"""You are an experienced blogger writing for "{cfg['site_name']}" ({cfg['tagline']}).
Write a genuinely helpful, accurate, original article titled around: "{topic}".

Rules:
- 1,200 to 1,500 words (never fewer than 1,100), plain friendly English for beginners, Indian readers where relevant.
- Start directly with a short intro (no H1 heading; the title is added separately).
- Use H2 and H3 headings (## and ###), short paragraphs, lists and a short FAQ at the end.
- Be specific and practical. Do NOT invent statistics, quotes, prices, studies or facts you are unsure about.
  If a number may change, say to check the official source.
{personal}- No filler, no clickbait, no mention of being an AI.
- Return ONLY JSON with keys: "title" (under 60 chars, includes main keyword),
  "description" (140-155 chars meta description), "body" (markdown article)."""

payload = {"contents": [{"parts": [{"text": prompt}]}],
           "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"}}
data, last_err = None, ""
for model in MODELS:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.load(r)
        print(f"Used model: {model}")
        break
    except urllib.error.HTTPError as e:
        last_err = f"{model}: HTTP {e.code} {e.read().decode()[:300]}"
        print("Model failed ->", last_err)
        if e.code not in (400, 404, 429, 503):
            sys.exit(f"Gemini API error: {last_err}")
if data is None:
    sys.exit(f"All Gemini models failed. Last error: {last_err}")

text = data["candidates"][0]["content"]["parts"][0]["text"]
art = json.loads(text)
title = art["title"].replace('"', "'").strip()
desc = art["description"].replace('"', "'").strip()
body = art["body"].strip()
if len(body.split()) < 600:
    sys.exit("Generated article too short; not saving.")

# Quality gate: anything that fails is saved as a draft instead of going live.
if auto:
    problems = []
    if "[ADD" in body: problems.append("placeholder left in text")
    if len(body.split()) < 800: problems.append("too short")
    if len(title) > 70: problems.append("title too long")
    if not 110 <= len(desc) <= 170: problems.append("description length")
    if body.count("## ") < 3: problems.append("too few headings")
    low = body.lower()
    if any(x in low for x in ("as an ai", "as a language model", "i tested", "i tried", "in my experience", "i personally")):
        problems.append("claims first-hand experience")
    if problems:
        print("Quality gate failed, saving as DRAFT:", "; ".join(problems))
        auto = False
    else:
        note = "*Plans, prices and features change. Check each tool's official page for current details.*"
        if note not in body:
            body = body.rstrip() + "\n\n" + note

slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:70]
today = datetime.date.today().isoformat()
fm = f'---\ntitle: "{title}"\ndescription: "{desc}"\ndate: {today}\ncategory: {category}\ndraft: {"false" if auto else "true"}\n---\n'
(POSTS / f"{today}-{slug}.md").write_text(fm + body + "\n", encoding="utf-8")

# remove used topic
remaining = [l for l in TOPICS.read_text(encoding="utf-8").splitlines() if l.strip() != line]
TOPICS.write_text("\n".join(remaining) + "\n", encoding="utf-8")
print(f"Created {'PUBLISHED' if auto else 'DRAFT'}: {title}")
