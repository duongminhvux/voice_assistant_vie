# syntax=docker/dockerfile:1.7
FROM python:3.11-slim

ARG INSTALL_VIENEU_SDK=false

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore \
    HF_HOME=/root/.cache/huggingface \
    HUGGINGFACE_HUB_CACHE=/root/.cache/huggingface/hub \
    XDG_CACHE_HOME=/root/.cache

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg curl libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements.txt
COPY requirements-vieneu.txt requirements-vieneu.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install -r requirements.txt && \
    if [ "$INSTALL_VIENEU_SDK" = "true" ]; then pip install -r requirements-vieneu.txt; fi

COPY app ./app

RUN mkdir -p /app/static/tts

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install nvidia-cublas-cu12 nvidia-cudnn-cu12==9.* && \
    pip install -r requirements.txt && \
    if [ "$INSTALL_VIENEU_SDK" = "true" ]; then pip install -r requirements-vieneu.txt; fi

ENV LD_LIBRARY_PATH=/usr/local/lib/python3.11/site-packages/nvidia/cublas/lib:/usr/local/lib/python3.11/site-packages/nvidia/cudnn/lib:$LD_LIBRARY_PATH
