import os
import json
import sys
import re
from collections import Counter
from datetime import datetime, timezone
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "can", "i", "you", "he",
    "she", "it", "we", "they", "my", "your", "his", "her", "its", "our",
    "their", "this", "that", "these", "those", "what", "how", "why", "when",
    "where", "who", "which", "if", "so", "than", "then", "just", "more",
    "about", "up", "out", "into", "through", "after", "before", "all",
    "any", "each", "most", "other", "some", "such", "no", "not", "only",
    "own", "same", "too", "very", "s", "t", "don", "get", "make", "like",
    "new", "best", "top", "vs", "amp", "video", "youtube",
}

CONTENT_PATTERNS = {
    "tutorial": r"\b(how to|tutorial|guide|learn|step.?by.?step|beginner|course|lesson|101)\b",
    "review": r"\b(review|honest|worth it|vs|compared|unboxing|tested|rating|opinion)\b",
    "listicle": r"\b(\d+ (best|top|ways|tips|tricks|tools|things)|best \d+|top \d+)\b",
    "vlog": r"\b(vlog|day in|week in|my life|behind the|routine|journey)\b",
    "news": r"\b(news|update|announcement|breaking|latest|release|2024|2025|2026)\b",
}


def classify_format(title: str) -> str:
    title_lower = title.lower()
    for fmt, pattern in CONTENT_PATTERNS.items():
        if re.search(pattern, title_lower):
            return fmt
    return "other"


def analyze(raw_path: str) -> dict:
    with open(raw_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    niche = data["niche"]
    videos = data["videos"]
    channels_raw = data["channels"]

    if not videos:
        return {"niche": niche, "error": "No videos found"}

    # Build channel subscriber lookup
    channel_subs = {c["channel_id"]: c["subscribers"] for c in channels_raw}

    # Enrich videos
    for v in videos:
        total = v["likes"] + v["comments"]
        v["engagement_rate"] = round((total / v["views"]) * 100, 3) if v["views"] > 0 else 0
        v["duration_minutes"] = round(v["duration_seconds"] / 60, 1)
        v["content_format"] = classify_format(v["title"])
        v["subscribers"] = channel_subs.get(v["channel_id"], 0)

    # Top 10 by views
    top_videos = sorted(videos, key=lambda v: v["views"], reverse=True)[:10]

    # Top 5 channels by subscribers
    channel_map = {}
    for v in videos:
        cid = v["channel_id"]
        if cid not in channel_map:
            channel_map[cid] = {
                "channel_id": cid,
                "channel_name": v["channel_name"],
                "subscribers": v["subscribers"],
                "video_count": 0,
                "total_views": 0,
            }
        channel_map[cid]["video_count"] += 1
        channel_map[cid]["total_views"] += v["views"]

    top_channels = sorted(channel_map.values(), key=lambda c: c["subscribers"], reverse=True)[:5]
    for ch in top_channels:
        ch["avg_views"] = (
            ch["total_views"] // ch["video_count"] if ch["video_count"] > 0 else 0
        )

    # Trending keywords
    all_words = []
    for v in videos:
        words = re.findall(r"\b[a-z]{3,}\b", v["title"].lower())
        all_words.extend(w for w in words if w not in STOPWORDS)
    top_keywords = [{"word": w, "count": c} for w, c in Counter(all_words).most_common(20)]

    # Content format distribution
    fmt_counter = Counter(v["content_format"] for v in videos)
    content_formats = [{"format": k, "count": v} for k, v in fmt_counter.most_common()]

    # Video length stats
    durations = [v["duration_minutes"] for v in videos if v["duration_minutes"] > 0]
    avg_duration = round(sum(durations) / len(durations), 1) if durations else 0

    # Average engagement
    engagement_rates = [v["engagement_rate"] for v in videos if v["engagement_rate"] > 0]
    avg_engagement = round(sum(engagement_rates) / len(engagement_rates), 3) if engagement_rates else 0

    stats = {
        "total_videos_analyzed": len(videos),
        "avg_engagement_rate": avg_engagement,
        "avg_duration_minutes": avg_duration,
        "top_videos": top_videos,
        "top_channels": top_channels,
        "top_keywords": top_keywords,
        "content_formats": content_formats,
        "duration_distribution": durations,
    }

    # AI insights via Gemini
    ai_insights = generate_ai_insights(niche, stats)

    return {
        "niche": niche,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "stats": stats,
        "ai_insights": ai_insights,
    }


def generate_ai_insights(niche: str, stats: dict) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "executive_summary": ["GEMINI_API_KEY not set — AI insights skipped."],
            "opportunities": [],
            "action_items": [],
        }

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")

    top_videos_summary = [
        {"title": v["title"], "views": v["views"], "engagement_rate": v["engagement_rate"],
         "format": v["content_format"], "duration_min": v["duration_minutes"]}
        for v in stats["top_videos"][:10]
    ]
    top_keywords = [kw["word"] for kw in stats["top_keywords"][:15]]
    top_channels = [
        {"name": c["channel_name"], "subscribers": c["subscribers"]}
        for c in stats["top_channels"]
    ]

    prompt = f"""You are a YouTube content strategy analyst. Analyze this data for the niche: "{niche}"

TOP 10 VIDEOS:
{json.dumps(top_videos_summary, indent=2)}

TOP KEYWORDS: {", ".join(top_keywords)}

TOP CHANNELS: {json.dumps(top_channels, indent=2)}

STATS:
- Total videos analyzed: {stats['total_videos_analyzed']}
- Average engagement rate: {stats['avg_engagement_rate']}%
- Average video duration: {stats['avg_duration_minutes']} minutes
- Content format breakdown: {json.dumps({f['format']: f['count'] for f in stats['content_formats']})}

Respond ONLY with valid JSON in this exact format:
{{
  "executive_summary": ["insight 1", "insight 2", "insight 3"],
  "opportunities": ["opportunity 1", "opportunity 2", "opportunity 3"],
  "action_items": ["action 1", "action 2", "action 3", "action 4", "action 5"]
}}

Each item should be a specific, actionable insight based on the actual data. Be concrete and data-driven."""

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        # Strip markdown code fences if present
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        return json.loads(text)
    except Exception as e:
        return {
            "executive_summary": [f"AI insights generation failed: {e}"],
            "opportunities": [],
            "action_items": [],
        }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze_data.py <raw_data_path>")
        sys.exit(1)

    raw_path = sys.argv[1]
    print(f"Analyzing: {raw_path}")
    result = analyze(raw_path)

    os.makedirs(".tmp", exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    safe_niche = re.sub(r"[^\w]", "_", result["niche"]).lower()
    output_path = f".tmp/analysis_{safe_niche}_{date_str}.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Analysis complete -> {output_path}")
    print(output_path)
