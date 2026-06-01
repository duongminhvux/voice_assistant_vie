# AI Voice Tutor — React + FastAPI + Ollama + TTS Gateway

Repo mẫu cho app học tiếng Anh / voice assistant cơ bản:

- Frontend React giao diện tối giản lấy cảm hứng từ Gemini.
- Đăng ký / đăng nhập đơn giản bằng JWT.
- Chat text với Ollama.
- Chọn model Ollama, nhập tên model rồi pull về.
- Nút pull đã có bước check: model có sẵn trong `ollama_data` thì skip, chưa có mới pull.
- Chọn giọng TTS qua TTS Gateway.
- WebSocket mic streaming: AudioWorklet gửi PCM 16 kHz về backend.
- Voice mức 2: nghe liên tục, partial transcript, im lặng vài giây thì chốt câu.
- Backend có Adapter pattern cho LLM/TTS/STT.
- Postgres trong Docker.
- Nginx reverse proxy và Cloudflare quick tunnel.

## Điểm mới: TTS Gateway

Backend chính **không cài VieNeu SDK** nữa. VieNeu SDK nặng và cần nhiều dependency native, nên được tách ra service riêng:

```txt
React frontend
  -> FastAPI backend nhẹ
     -> LLM adapter: Ollama
     -> STT adapter: Faster-Whisper
     -> TTS adapter: HTTP gateway
        -> tts-gateway
           -> provider hiện tại: VieNeu remote SDK
              -> vieneu-tts:23333/v1
```

Lợi ích:

```txt
- ai-backend không bị phình image.
- VieNeu SDK/decode nằm riêng trong ai-tts-gateway.
- Sau này đổi VieNeu -> F5/Fish/Edge chỉ sửa provider trong tts-gateway.
- Frontend và backend API không đổi.
```

## Tối ưu dung lượng / cache đã áp dụng

### Model không nằm trong image

Các model/cache được để ở Docker volume:

```yaml
ollama_data:             /root/.ollama                 # model Ollama
faster_whisper_cache:    /root/.cache/huggingface      # model Faster-Whisper
huggingface_cache:       /root/.cache/huggingface      # VieNeu/gateway cache
postgres_data:           /var/lib/postgresql/data      # DB
backend_static:          /app/static                   # file audio tts sinh ra
```

Rebuild backend/frontend không làm mất model. Không chạy `docker system prune -a --volumes` nếu muốn giữ DB/model/cache.

### Backend không kéo CUDA/torch mặc định

Đã bỏ `silero-vad` khỏi backend để tránh kéo `torch`, `torchaudio`, `nvidia-cublas`, `nvidia-cudnn`... làm image phình 10GB+. VAD mặc định là energy-based bằng `numpy`.

Backend cũng không cài VieNeu SDK:

```env
INSTALL_VIENEU_SDK=false
```

### Docker build cache

Dockerfile dùng BuildKit cache cho pip/npm:

```dockerfile
RUN --mount=type=cache,target=/root/.cache/pip pip install ...
RUN --mount=type=cache,target=/root/.npm npm install ...
```

Backend Dockerfile copy `requirements.txt` trước, cài package, rồi mới copy code app. Vì vậy sửa code không làm pip tải lại nếu requirements không đổi.

Bật BuildKit khi build thủ công:

```powershell
$env:DOCKER_BUILDKIT=1
docker compose build backend
```

## Việc cần có trước

- Docker Desktop.
- Nếu dùng GPU: NVIDIA driver + NVIDIA Container Toolkit / GPU support trong Docker Desktop.
- Container VieNeu server đang chạy tên `vieneu-tts`, hoặc bật compose profile `vieneu`.

VieNeu server cần expose:

```txt
http://vieneu-tts:23333/v1/models
http://vieneu-tts:23333/v1/chat/completions
```

Lưu ý: `/v1` trả 404 là bình thường, vì `/v1` chỉ là base path. Endpoint thật là `/v1/models`.

## Chạy nhanh trên Windows PowerShell

```powershell
cd ai_voice_assistant
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start.ps1
```

Mở:

```txt
http://localhost:8080
```

Nếu Ollama chưa có model:

```powershell
.\scripts\pull-qwen.ps1
```

Hoặc vào giao diện, nhập `qwen2.5:3b` rồi bấm nút pull. Nếu model đã tồn tại trong volume `ollama_data`, backend sẽ skip.

## Nếu VieNeu đang chạy riêng rồi

Kiểm tra tên container:

```powershell
docker ps
```

Nếu tên chưa phải `vieneu-tts`, đổi tên:

```powershell
docker rename ten_random_hien_tai vieneu-tts
```

Nối container VieNeu vào network chung:

```powershell
.\scripts\connect-vieneu.ps1
```

Test từ backend:

```powershell
docker exec -it ai-backend python -c "import urllib.request; print(urllib.request.urlopen('http://vieneu-tts:23333/v1/models', timeout=10).read()[:500])"
```

Test gateway:

```powershell
curl.exe http://localhost:9000/health
```

Test TTS gateway:

```powershell
$body = @{ text = "Xin chào, mình là trợ lý AI."; voice = "default"; language = "vi"; style = "natural" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:9000/tts" -ContentType "application/json" -Body $body
```

Nếu trả `audio_url`, mở:

```txt
http://localhost:8080/static/tts/<file>.wav
```

## Nếu muốn Compose quản lý cả VieNeu

Mặc định profile VieNeu bị tắt để không xung đột với container VieNeu đang chạy riêng. Muốn bật:

```powershell
docker compose --profile vieneu up -d
```

Profile này mount model/cache vào volume `huggingface_cache`.

## Tạo Cloudflare quick tunnel

```powershell
.\scripts\start-tunnel.ps1
```

Xem log, copy URL `trycloudflare.com` mà cloudflared in ra.

## Adapter để sau này thay model

### LLM

Hiện tại:

```env
LLM_PROVIDER=ollama
LLM_BASE_URL=http://ollama:11434
LLM_MODEL=qwen2.5:3b
```

Sau này muốn đổi model Ollama chỉ cần đổi `LLM_MODEL`, hoặc pull model từ UI.

### TTS trong backend

Backend chỉ gọi gateway:

```env
TTS_PROVIDER=gateway
TTS_GATEWAY_URL=http://tts-gateway:9000
```

### TTS trong gateway

Gateway hiện dùng VieNeu remote:

```env
GATEWAY_TTS_PROVIDER=vieneu_remote
VIENEU_API_BASE=http://vieneu-tts:23333/v1
VIENEU_MODEL_ID=pnnbao-ump/VieNeu-TTS-v2
```

Nếu muốn test flow không cần VieNeu:

```env
GATEWAY_TTS_PROVIDER=mock
```

Sau này muốn đổi sang F5/Fish thì thêm provider mới trong `tts-gateway/app/providers/`, rồi đổi `GATEWAY_TTS_PROVIDER`.

## Lưu ý quan trọng về voice streaming

Frontend không dùng MediaRecorder WebM chunks; nó dùng AudioWorklet để gửi PCM 16 kHz mono. Cách này dễ xử lý VAD/STT hơn khi streaming.

Flow:

```txt
Mic -> AudioWorklet -> WebSocket bytes -> backend VAD -> Faster-Whisper partial/final -> Ollama -> TTS Gateway -> audio_url
```

Mặc định STT chạy CPU để giữ 8GB VRAM cho Ollama + VieNeu:

```env
STT_DEVICE=cpu
STT_COMPUTE_TYPE=int8
```

## Các endpoint chính

```txt
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me
POST /api/chat
GET  /api/models
POST /api/models/pull
GET  /api/tts/voices
POST /api/tts
WS   /ws/voice

GET  http://localhost:9000/health       # tts-gateway debug
GET  http://localhost:9000/voices       # tts-gateway debug
POST http://localhost:9000/tts          # tts-gateway debug
```

## Debug dung lượng

Xem Docker đang ăn bao nhiêu:

```powershell
docker system df -v
```

Xem package nặng trong backend:

```powershell
docker exec -it ai-backend sh -c "du -h -d1 /usr/local/lib/python3.11/site-packages | sort -h | tail -30"
```

Kiểm tra backend còn kéo torch/nvidia không:

```powershell
docker exec -it ai-backend pip list | findstr /i "torch torchaudio nvidia cuda cublas cudnn"
```

docker run -d --name vietneu-tts --gpus all -p 23333:23333 -v huggingface_cache:/root/.cache/huggingface pnnbao/vieneu-tts:latest --tunnel