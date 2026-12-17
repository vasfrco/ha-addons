FROM python:3.13-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl unzip ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN A="$(uname -m)" \
 && curl -fsSL "https://github.com/denoland/deno/releases/latest/download/deno-${A}-unknown-linux-gnu.zip" -o /tmp/deno.zip \
 && unzip /tmp/deno.zip -d /usr/local/bin && rm /tmp/deno.zip && deno --version
RUN pip install --no-cache-dir aiohttp "yt-dlp[default]"
COPY server.py run.sh /app/
CMD ["sh", "/app/run.sh"]
