# Workflow: YouTube Niche Analysis

## Objective
Generate a professional Profit+ slide deck report analyzing YouTube trends for any given niche, delivered to the user's email via Telegram bot command.

## Trigger
User sends `/analyze <niche>` in Telegram. The Cloudflare Worker validates the request, retrieves the user's registered email from KV storage, then fires a `repository_dispatch` event to GitHub Actions.

## Required Inputs
| Input | Source | Notes |
|-------|--------|-------|
| `niche` | Telegram message | Text after `/analyze` command |
| `recipient_email` | Cloudflare KV | Registered via `/register` command |
| `chat_id` | Telegram update | Used for progress notifications |

## Required Secrets (GitHub)
| Secret | Where to get it |
|--------|----------------|
| `YOUTUBE_API_KEY` | Google Cloud Console → APIs & Services → Credentials |
| `GEMINI_API_KEY` | aistudio.google.com → Get API key (free, same Google account) |
| `GMAIL_CLIENT_ID` | Run `tools/auth_gmail_local.py` once |
| `GMAIL_CLIENT_SECRET` | Run `tools/auth_gmail_local.py` once |
| `GMAIL_REFRESH_TOKEN` | Run `tools/auth_gmail_local.py` once |
| `GMAIL_SENDER` | Your Gmail address (e.g. yourname@gmail.com) |
| `TELEGRAM_BOT_TOKEN` | BotFather → /newbot |

## Required Cloudflare Env Vars
| Variable | Value |
|----------|-------|
| `TELEGRAM_BOT_TOKEN` | Same as above |
| `GITHUB_PAT` | GitHub Personal Access Token with `repo` write scope |
| `GITHUB_REPO` | `username/repo-name` |

## Pipeline Steps

### Step 1 — Scrape YouTube (`tools/scrape_youtube.py`)
```
python tools/scrape_youtube.py "<niche>"
```
- Calls YouTube Data API v3: search → video stats → channel stats
- Quota cost: ~170 units per run (budget: 10,000/day)
- Output: `.tmp/raw_data_{niche}_{date}.json`

**Edge cases:**
- Quota exceeded (429): script exits with error, Actions notifies Telegram
- No results found: script returns empty videos array, downstream steps handle gracefully
- Rate limit: YouTube API rarely rate-limits on free tier for these volumes

### Step 2 — Analyze Data (`tools/analyze_data.py`)
```
python tools/analyze_data.py ".tmp/raw_data_..."
```
- Computes: engagement rates, keywords, content formats, top videos/channels, duration stats
- Calls Gemini 2.0 Flash API for AI-generated insights (free tier, 1,500 req/day)
- Output: `.tmp/analysis_{niche}_{date}.json`

**Edge cases:**
- `GEMINI_API_KEY` not set: AI insights section returns placeholder, slides still generate
- Gemini API error: caught, logged, fallback empty insights used
- Gemini JSON parse failure: regex strips code fences before parsing; if still fails, returns error string in executive_summary field

### Step 3 — Create Slides (`tools/create_slides.py`)
```
python tools/create_slides.py ".tmp/analysis_..."
```
- Builds 10-slide .pptx with Profit+ branding using python-pptx + matplotlib
- Charts saved as PNG bytes in memory and embedded (no temp chart files)
- Logo loaded from `Logo Profit+ (3) .png` at project root
- Output: `.tmp/report_{niche}_{date}.pptx`

**Edge cases:**
- Logo file missing: slide generation continues without logo (no crash)
- Empty data (0 videos): slides generate but tables/charts will be empty

### Step 4 — Send Email (`tools/send_email.py`)
```
python tools/send_email.py ".tmp/report_..." "<email>" "<niche>"
```
- Authenticates with Gmail API using refresh token (no interactive login)
- Sends branded HTML email + .pptx attachment
- Output: logs message ID to stdout

**Edge cases:**
- Gmail auth failure: check that refresh token hasn't expired (re-run auth_gmail_local.py if needed)
- Email bounce: not handled at script level; Gmail delivery failures go to sender inbox

## Telegram Commands Reference
| Command | Action |
|---------|--------|
| `/register your@email.com` | Save email to Cloudflare KV |
| `/analyze <niche>` | Trigger analysis pipeline |
| `/myemail` | Show registered email |
| `/help` | Show usage instructions |

## Quota & Cost Summary
| Service | Free Limit | Usage per run |
|---------|-----------|---------------|
| YouTube Data API v3 | 10,000 units/day | ~170 units |
| Gemini API (2.0 Flash) | 1,500 req/day | 1 request |
| GitHub Actions | Unlimited (public repo) | ~5–10 min |
| Cloudflare Workers | 100k req/day | 1 request |
| Gmail API | Free | 1 email |
| **Total cost** | **$0** | — |

## First-Time Setup Checklist
- [ ] Google Cloud: enable YouTube Data API v3 + Gmail API
- [ ] Get YouTube API key → add as `YOUTUBE_API_KEY` GitHub secret
- [ ] Get Gemini API key from aistudio.google.com → add as `GEMINI_API_KEY` GitHub secret
- [ ] Run `python tools/auth_gmail_local.py` locally → add 3 secrets to GitHub
- [ ] Create GitHub repo (public), push code, configure all 7 secrets
- [ ] Create Telegram bot via BotFather → add `TELEGRAM_BOT_TOKEN` to GitHub secrets
- [ ] Deploy `cloudflare/worker.js` to Cloudflare Workers
- [ ] Create KV namespace `USER_EMAILS`, bind it to worker
- [ ] Set worker env vars: `TELEGRAM_BOT_TOKEN`, `GITHUB_PAT`, `GITHUB_REPO`
- [ ] Register Telegram webhook: `https://api.telegram.org/bot{TOKEN}/setWebhook?url={WORKER_URL}`
- [ ] Test: send `/register test@email.com` then `/analyze AI tools`

## Output Slide Structure
1. Title slide — niche name, date, Profit+ branding
2. Executive Summary — 3 AI-generated key insights
3. Top 10 Trending Videos — table with views + engagement
4. Engagement Rate Chart — horizontal bar chart
5. Trending Keywords — frequency bar chart
6. Content Format Breakdown — pie chart
7. Top 5 Channels — subscriber + avg views table
8. Video Length Sweet Spot — histogram with average line
9. Opportunities & Gaps — 3 AI-generated opportunities
10. Action Items — 5 AI-generated recommendations
