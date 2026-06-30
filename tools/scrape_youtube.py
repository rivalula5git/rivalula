import os
import json
import sys
import re
from datetime import datetime, timezone
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
MAX_VIDEOS = 50


def parse_duration(iso_duration: str) -> int:
    """Convert ISO 8601 duration (PT4M13S) to total seconds."""
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def scrape(niche: str, max_videos: int = MAX_VIDEOS) -> dict:
    youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

    # Search for top videos in the niche (100 quota units)
    search_resp = youtube.search().list(
        q=niche,
        part="id,snippet",
        type="video",
        maxResults=min(max_videos, 50),
        order="relevance",
        relevanceLanguage="en",
    ).execute()

    video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])]
    if not video_ids:
        return {"niche": niche, "videos": [], "channels": []}

    # Get full video stats (1 unit per video)
    videos_resp = youtube.videos().list(
        id=",".join(video_ids),
        part="snippet,statistics,contentDetails",
    ).execute()

    videos = []
    channel_ids = set()
    for item in videos_resp.get("items", []):
        stats = item.get("statistics", {})
        snippet = item.get("snippet", {})
        channel_ids.add(snippet.get("channelId", ""))
        videos.append({
            "video_id": item["id"],
            "title": snippet.get("title", ""),
            "channel_id": snippet.get("channelId", ""),
            "channel_name": snippet.get("channelTitle", ""),
            "published_at": snippet.get("publishedAt", ""),
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comments": int(stats.get("commentCount", 0)),
            "duration_seconds": parse_duration(
                item.get("contentDetails", {}).get("duration", "PT0S")
            ),
            "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
        })

    # Get channel stats (1 unit per channel, batch up to 50)
    channel_ids = list(channel_ids)[:50]
    channels_resp = youtube.channels().list(
        id=",".join(channel_ids),
        part="snippet,statistics",
    ).execute()

    channels = []
    for item in channels_resp.get("items", []):
        stats = item.get("statistics", {})
        channels.append({
            "channel_id": item["id"],
            "channel_name": item.get("snippet", {}).get("title", ""),
            "subscribers": int(stats.get("subscriberCount", 0)),
            "total_views": int(stats.get("viewCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
        })

    return {
        "niche": niche,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "videos": videos,
        "channels": channels,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scrape_youtube.py <niche>")
        sys.exit(1)

    niche = sys.argv[1]
    max_v = int(sys.argv[2]) if len(sys.argv) > 2 else MAX_VIDEOS

    print(f"Scraping YouTube for niche: '{niche}'...")
    data = scrape(niche, max_v)

    os.makedirs(".tmp", exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    safe_niche = re.sub(r"[^\w]", "_", niche).lower()
    output_path = f".tmp/raw_data_{safe_niche}_{date_str}.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Saved {len(data['videos'])} videos, {len(data['channels'])} channels -> {output_path}")
    print(output_path)
