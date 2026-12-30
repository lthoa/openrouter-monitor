import os
import requests

OR_BASE = "https://openrouter.ai"
MODEL_PATH = "deepseek/deepseek-v4.1-flash-1214/endpoints"
URL = f"{OR_BASE}/{MODEL_PATH}"

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

CACHE_HIT_RATIO = 0.90  # 90% cache hit
MIN_UPTIME = 99.0       # Uptime tối thiểu 99%
MIN_SPEED = 100         # Tốc độ tối thiểu 100 tok/s

def main():
    resp = requests.get(URL, timeout=15).json()
    endpoints = resp.get("data", {}).get("endpoints", [])

    ranked = []
    for ep in endpoints:
        pricing = ep.get("pricing", {})
        p_in = float(pricing.get("prompt", 0)) * 1_000_000
        p_out = float(pricing.get("completion", 0)) * 1_000_000
        p_cache = float(pricing.get("input_cache_read", pricing.get("prompt", 0))) * 1_000_000

        uptime = ep.get("uptime_last_30m") or 100
        speed = ep.get("throughput") or 0
        latency = ep.get("latency") or 0
        params = ep.get("supported_parameters", [])

        if "tools" not in params or p_in <= 0 or uptime < MIN_UPTIME or speed < MIN_SPEED:
            continue

        eff_in = (CACHE_HIT_RATIO * p_cache) + ((1 - CACHE_HIT_RATIO) * p_in)
        score = (eff_in * 15) + p_out - (speed * 0.0003)

        ranked.append({
            "provider": ep.get("provider_name"),
            "tag": ep.get("tag") or ep.get("provider_name"),
            "eff_in": eff_in,
            "p_in": p_in,
            "p_cache": p_cache,
            "p_out": p_out,
            "speed": round(speed),
            "latency": f"{latency:.2f}",
            "uptime": f"{uptime:.2f}",
            "score": score
        })

    ranked.sort(key=lambda x: x["score"])
    top5 = ranked[:5]

    msg = "📊 *TOP 5 PROVIDER DEEPSEEK V4.1 FLASH HÔM NAY*\n"
    msg += "_(Tính theo Cache Hit 90%, hỗ trợ Tools)_\n\n"

    for idx, r in enumerate(top5):
        medal = ["🥇", "🥈", "🥉"][idx] if idx < 3 else f"{idx + 1}."
        msg += f"{medal} *{r['provider']}* (`{r['tag']}`)\n"
        msg += f"   • Eff Input: *${r['eff_in']:.5f}/M* (Cache: ${r['p_cache']:.4f} | Miss: ${r['p_in']:.3f})\n"
        msg += f"   • Output: *${r['p_out']:.3f}/M*\n"
        msg += f"   • Tốc độ: {r['speed']} tok/s | Ping: {r['latency']}s | Up: {r['uptime']}%\n\n"

    if top5:
        msg += f"💡 *Gợi ý khóa hôm nay:* `{top5[0]['tag']}`"

    tg_host = "https://telegram.org"
    tg_url = f"{tg_host}/bot{BOT_TOKEN}/sendMessage"
    
    res = requests.post(tg_url, json={
        "chat_id": CHAT_ID,
        "text": msg,
        "parse_mode": "Markdown"
    }, timeout=15)
    
    if not res.ok:
        print("Telegram Error:", res.text)
    res.raise_for_status()
    print("Sent Telegram report successfully!")

if __name__ == "__main__":
    main()
