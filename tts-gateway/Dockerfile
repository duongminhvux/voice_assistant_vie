# syntax=docker/dockerfile:1.7
# This image already contains the VieNeu runtime/SDK and decoder dependencies.
# Keeping it in a separate service prevents ai-backend from becoming huge.
FROM pnnbao/vieneu-tts:latest

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/root/.cache/huggingface \
    HUGGINGFACE_HUB_CACHE=/root/.cache/huggingface/hub \
    XDG_CACHE_HOME=/root/.cache

WORKDIR /gateway
COPY app ./gateway

# Some upstream images define an entrypoint that starts the VieNeu server.
# Clear it so this container starts the gateway instead.
ENTRYPOINT []
EXPOSE 9000
CMD ["python", "-m", "uvicorn", "gateway.main:app", "--host", "0.0.0.0", "--port", "9000"]
