# syntax=docker/dockerfile:1.7
# This image already contains the VieNeu runtime/SDK and decoder dependencies.
# Keeping it in a separate service prevents ai-backend from becoming huge.
FROM pnnbao/vieneu-tts:latest

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/root/.cache/huggingface \
    HUGGINGFACE_HUB_CACHE=/root/.cache/huggingface/hub \
    XDG_CACHE_HOME=/root/.cache \
    PYTHONPATH=/gateway

WORKDIR /gateway

# Copy toàn bộ nội dung trong thư mục app ra thẳng thư mục làm việc /gateway
COPY app/ .

ENTRYPOINT []
EXPOSE 9000
# Chạy trực tiếp main:app thay vì gọi module lồng gateway.main:app
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9000"]
