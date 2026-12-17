"""YouTube Audio: downloads the audio track of a YouTube link and serves it as M4A."""
import asyncio
import json
import os
import re

from aiohttp import web

PORT = 8765
CACHE = "/data/cache"
KEEP = 15  # how many audio files to keep
FORMAT = "ba[ext=m4a][format_note*=original]/ba[ext=m4a]/b[ext=mp4]"
ID_RE = re.compile(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})")
ONLY_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

os.makedirs(CACHE, exist_ok=True)
locks: dict[str, asyncio.Lock] = {}


def video_id(text: str) -> str | None:
    text = (text or "").strip()
    if ONLY_ID.match(text):
        return text
    m = ID_RE.search(text)
    return m.group(1) if m else None


def cleanup() -> None:
    files = sorted(
        (os.path.join(CACHE, f) for f in os.listdir(CACHE) if f.endswith(".m4a")),
        key=os.path.getmtime,
        reverse=True,
    )
    for old in files[KEEP:]:
        for p in (old, old[:-4] + ".json"):
            try:
                os.remove(p)
            except OSError:
                pass


async def fetch(vid: str) -> dict:
    audio = os.path.join(CACHE, f"{vid}.m4a")
    meta = os.path.join(CACHE, f"{vid}.json")
    lock = locks.setdefault(vid, asyncio.Lock())
    async with lock:
        if not os.path.exists(audio):
            tmp = os.path.join(CACHE, f"{vid}.part.m4a")
            proc = await asyncio.create_subprocess_exec(
                "yt-dlp", "--no-playlist", "--no-warnings", "-f", FORMAT,
                "-o", tmp, "--force-overwrites", "--print", "after_move:%(title)s",
                f"https://www.youtube.com/watch?v={vid}",
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            out, err = await proc.communicate()
            if proc.returncode != 0 or not os.path.exists(tmp):
                raise RuntimeError(err.decode(errors="ignore").strip()[-500:] or "yt-dlp failed")
            os.replace(tmp, audio)
            title = out.decode(errors="ignore").strip().splitlines()[-1] if out.strip() else vid
            with open(meta, "w", encoding="utf-8") as f:
                json.dump({"id": vid, "title": title}, f, ensure_ascii=False)
            cleanup()
        else:
            os.utime(audio)
    try:
        with open(meta, encoding="utf-8") as f:
            info = json.load(f)
    except OSError:
        info = {"id": vid, "title": vid}
    info["path"] = f"/a/{vid}.m4a"
    return info


async def prepare(request: web.Request) -> web.Response:
    vid = video_id(request.query.get("url", ""))
    if not vid:
        return web.json_response({"error": "Не похоже на ссылку YouTube"}, status=400)
    try:
        info = await fetch(vid)
    except Exception as exc:  # noqa: BLE001
        print(f"[error] {vid}: {exc}")
        return web.json_response({"error": str(exc)}, status=500)
    print(f"[ready] {vid}: {info['title']}")
    return web.json_response(info)


async def audio(request: web.Request) -> web.StreamResponse:
    vid = request.match_info["vid"]
    if not ONLY_ID.match(vid):
        raise web.HTTPNotFound()
    try:
        await fetch(vid)
    except Exception as exc:  # noqa: BLE001
        print(f"[error] {vid}: {exc}")
        raise web.HTTPBadGateway(text=str(exc))
    resp = web.FileResponse(os.path.join(CACHE, f"{vid}.m4a"))
    resp.content_type = "audio/mp4"
    return resp


async def index(_: web.Request) -> web.Response:
    return web.Response(text="YouTube Audio is running", content_type="text/plain")


app = web.Application()
app.add_routes([
    web.get("/", index),
    web.get("/prepare", prepare),
    web.get(r"/a/{vid}.m4a", audio),
])

if __name__ == "__main__":
    print(f"YouTube Audio listening on port {PORT}")
    web.run_app(app, port=PORT, print=None)
