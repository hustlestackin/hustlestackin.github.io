# Your blog: setup guide (tonight's plan, about 60-75 minutes)

## Read this first: what is realistic

- **AdSense cannot earn from day one.** You must apply, Google reviews the site (days to a few weeks), and approval needs real, original content, the policy pages (already included), and in practice **your own domain**. Free `github.io` addresses are often rejected. A `.com`/`.in` domain costs roughly Rs 100-900 for the first year. Everything else here is free.
- **Traffic takes months, not days.** New sites usually need 3-6 months before Google sends steady visitors. Nobody can promise a ranking. What helps: useful articles, one clear niche, steady posting, and good basics (all built in).
- **Don't auto-publish raw AI articles.** Google's spam policy and AdSense both penalise mass low-value content. The daily workflow therefore saves each article as a **draft**. Spend 5-10 minutes editing it (add your own experience, fix errors), then set `draft: false`. Once you trust the quality you can turn on auto-publish.
- **Never click your own ads.** It gets AdSense accounts banned.

## What you have

A fast static site: home, archive, categories, About, Contact, Privacy, Terms, Disclaimer, newsletter box on every page, sitemap, robots.txt, RSS, schema markup, canonical tags, dark mode, mobile friendly. Three starter articles. A daily GitHub Action that drafts a new article.

## Step 1. GitHub account and repository (10 min)

1. Sign up at https://github.com (free).
2. Click **New repository**. Name it exactly `YOUR-USERNAME.github.io` (your real username). Make it **Public**.
3. Click **uploading an existing file** and drag in everything from this folder (including the hidden `.github` folder; if your file picker hides it, use GitHub Desktop or drag the whole folder). Commit.

## Step 2. Edit config.json (5 min)

Open `config.json` on GitHub (pencil icon) and change:

- `site_name`, `tagline`, `author`, `author_bio`
- `email` (shown on About, Contact, Privacy)
- `site_url`: `https://YOUR-USERNAME.github.io` (or your custom domain later)

## Step 3. Turn on hosting (3 min)

Repository **Settings > Pages > Source: GitHub Actions**. Then open the **Actions** tab and run **Build and deploy site**. In about a minute your site is live at your `site_url`.

## Step 4. Google Search Console (10 min)

1. https://search.google.com/search-console, add your site (URL prefix), verify (HTML tag method: paste the meta tag into `build.py` inside `<head>`, or verify via DNS if you have a domain).
2. **Sitemaps**: submit `sitemap.xml`.
3. Use **URL inspection > Request indexing** on your home page and each article.

## Step 5. Newsletter (10 min)

1. Create a free account at https://buttondown.com (free for small lists).
2. Find the embed-subscribe form URL, shaped like `https://buttondown.com/api/emails/embed-subscribe/YOUR-NAME`.
3. Paste it into `newsletter_action` in `config.json`.

## Step 6. Daily articles (10 min)

1. Get a free key at https://aistudio.google.com/apikey.
2. Repo **Settings > Secrets and variables > Actions > New repository secret**: name `GEMINI_API_KEY`, paste the key.
3. **Actions > Daily post > Run workflow** to test. A draft appears in `content/posts/`.
4. Edit it, change `draft: true` to `draft: false`, commit. The site redeploys automatically.
5. Add topics to `scripts/topics.txt` (one per line, `Category | Topic`). It runs daily at 7:00 IST.
6. Optional, later: set repo variable `AUTO_PUBLISH` to `true` to skip review (not recommended at first).

Free API limits can change; if the workflow errors, check the Actions log.

## Step 7. Get a domain, then apply for AdSense (when you have ~15-20 good articles)

1. Buy a domain, then in `config.json` set `custom_domain` and `site_url`. In Settings > Pages add the domain and enable HTTPS.
2. Apply at https://adsense.google.com. Add the site, put your publisher ID (like `ca-pub-1234567890123456`) in `adsense_client` in `config.json`. The site then adds the AdSense script and `ads.txt` automatically.
3. If you get traffic from the EU/UK, enable Google's consent message in the AdSense dashboard.

## Growth checklist (what actually moves rankings)

- Stick to one niche: AI tools and side hustles for Indians (HustleStack). Change the topics file if you prefer another.
- Aim for one genuinely useful article a day, or at least 3-4 a week, over a daily weak one.
- Target specific searches ("how to summarise a PDF with AI") rather than broad ones.
- Add your own screenshots, examples and opinions to each draft.
- Share each article on LinkedIn, Reddit (where allowed), Quora, X and WhatsApp groups. Early traffic often comes from here.
- Link related articles to each other and update old posts.
- Check Search Console weekly for queries that already get impressions and write more on them.

## Quick commands (optional, if you use a terminal)

```
pip install -r requirements.txt
python build.py        # builds into ./public
```

## Making HustleStack different (important for ranking)

Each drafted article contains lines like `[ADD YOUR OWN TEST RESULT HERE]`. Replace them with something real: a screenshot, the price in rupees, what worked or failed for you. Delete any marker you don't fill. Posts with first-hand results are the ones that keep ranking as AI summaries take over generic how-to content.


## Publishing workflow (Gemini writes, Claude maintains the site)

1. In Gemini, create a Gem using the instructions in `docs/gemini-article-prompt.md`.
2. Ask it for an article (or several). Replace each `[ADD MY OWN TEST RESULT HERE]` with something real, or delete the line.
3. Add each file to `content/posts/` named like `2026-12-10-short-title.md`.
4. The `date:` line decides when it goes live. Future dates are published automatically by the 06:00 IST daily build.
