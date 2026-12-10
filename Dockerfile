FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-web.txt

# Fonts are vendored, so no system font packages are needed.
COPY fonts/ ./fonts/
COPY art/ ./art/
COPY static/ ./static/
COPY templates/ ./templates/
# Everything app.py imports or runs: page/preview/qr are imported at start-up,
# build/tile are run as subprocesses. A module missing here is a crash on boot.
COPY build.py tile.py app.py page.py preview.py qr.py hebyear.py verify.py ./

# Generated PDFs live here. Mount a volume to keep the cache across restarts;
# without one it simply rebuilds on demand.
ENV CACHE_DIR=/app/cache
RUN mkdir -p /app/cache

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
