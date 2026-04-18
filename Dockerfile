FROM williamimoh/actian-vectorai-db:latest AS vectorai

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    LD_LIBRARY_PATH=/usr/local/actianvectorai/lib

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libatomic1 \
    libzstd1 \
    && rm -rf /var/lib/apt/lists/*

COPY actian-exchange/requirements.txt /tmp/actian-exchange-requirements.txt

RUN pip install --upgrade pip && \
    pip install -r /tmp/actian-exchange-requirements.txt

COPY --from=vectorai /usr/local/actianvectorai /usr/local/actianvectorai
COPY vendor/actian_vectorai /tmp/actian_vectorai
COPY vendor/actian_vectorai-0.1.0b2.dist-info /tmp/actian_vectorai-0.1.0b2.dist-info

RUN python - <<'PY'
import os
import shutil
import site

site_packages = site.getsitepackages()[0]
shutil.copytree("/tmp/actian_vectorai", os.path.join(site_packages, "actian_vectorai"), dirs_exist_ok=True)
shutil.copytree(
    "/tmp/actian_vectorai-0.1.0b2.dist-info",
    os.path.join(site_packages, "actian_vectorai-0.1.0b2.dist-info"),
    dirs_exist_ok=True,
)
PY

COPY . /app
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN chmod +x /usr/local/bin/docker-entrypoint.sh

WORKDIR /app/actian-exchange

EXPOSE 8000 50051

CMD ["/usr/local/bin/docker-entrypoint.sh"]
