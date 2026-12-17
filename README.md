# Home Assistant add-ons

## YouTube Audio
Turns a YouTube / YouTube Music link into a plain audio file (AAC/M4A) served over the local network,
so Sonos and other speakers can play it through Home Assistant.

API (port 8765):
- `GET /prepare?url=<link>` – downloads the audio, returns JSON `{"id", "title", "path"}`
- `GET /a/<id>.m4a` – the audio file (supports seeking)
