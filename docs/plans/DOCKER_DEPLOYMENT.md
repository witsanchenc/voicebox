# Docker 部署指南

**状态：** 为 v0.2.0 开发中
**请求者：** Reddit 社区（[帖子](https://reddit.com/r/LocalLLaMA/...)）

## 概述

Docker 支持使 Voicebox 更易于部署，尤其适用于：

- **一致的环境**：在开发/预发布/生产环境中保持相同的设置
- **GPU 透传**：轻松访问 NVIDIA/AMD GPU
- **服务器部署**：在无头 Linux 服务器上运行
- **多用户设置**：为每个用户/团队隔离实例
- **云平台**：部署到 AWS、GCP、Azure、DigitalOcean

## 快速开始

### 使用预构建镜像（推荐）

```bash
# 仅 CPU 版本
docker run -p 8000:8000 -v voicebox-data:/app/data \
  ghcr.io/jamiepine/voicebox:latest

# NVIDIA GPU 版本
docker run --gpus all -p 8000:8000 -v voicebox-data:/app/data \
  ghcr.io/jamiepine/voicebox:latest-cuda

# AMD GPU 版本（实验性）
docker run --device=/dev/kfd --device=/dev/dri -p 8000:8000 \
  -v voicebox-data:/app/data \
  ghcr.io/jamiepine/voicebox:latest-rocm
```

然后打开：`http://localhost:8000`

### 使用 Docker Compose（最简单）

创建 `docker-compose.yml`：

```yaml
version: '3.8'

services:
  voicebox:
    image: ghcr.io/jamiepine/voicebox:latest-cuda
    ports:
      - "8000:8000"
    volumes:
      - voicebox-data:/app/data
      - huggingface-cache:/root/.cache/huggingface
    environment:
      - GPU_MEMORY_FRACTION=0.8  # 使用 80% 的 GPU 内存
      - TTS_MODE=local
      - WHISPER_MODE=local
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

volumes:
  voicebox-data:
  huggingface-cache:
```

运行：
```bash
docker compose up -d
```

## 从源码构建

### 基础 Dockerfile

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# 复制应用程序
COPY backend/ /app/backend/
COPY requirements.txt /app/

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir git+https://github.com/QwenLM/Qwen3-TTS.git

# 创建数据目录
RUN mkdir -p /app/data

# 暴露端口
EXPOSE 8000

# 运行服务器
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

构建并运行：
```bash
docker build -t voicebox .
docker run -p 8000:8000 -v $(pwd)/data:/app/data voicebox
```

### 多阶段构建（优化版）

通过分离构建和运行阶段来减小镜像大小：

```dockerfile
# Dockerfile.optimized
# 阶段 1：构建依赖
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y \
    git build-essential && \
    rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir --target=/build/packages \
    -r requirements.txt

RUN pip install --no-cache-dir --target=/build/packages \
    git+https://github.com/QwenLM/Qwen3-TTS.git

# 阶段 2：运行环境
FROM python:3.11-slim

WORKDIR /app

# 仅安装运行时依赖
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# 从构建阶段复制已安装的包
COPY --from=builder /build/packages /usr/local/lib/python3.11/site-packages/

# 复制应用程序代码
COPY backend/ /app/backend/

# 创建数据目录
RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

构建：
```bash
docker build -f Dockerfile.optimized -t voicebox:slim .
```

## GPU 支持

### NVIDIA GPU（CUDA）

**Dockerfile：**
```dockerfile
FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

# 安装 Python
RUN apt-get update && apt-get install -y \
    python3.11 python3-pip git ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 安装支持 CUDA 的 PyTorch
COPY backend/requirements.txt .
RUN pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# 安装其他依赖
RUN pip3 install -r requirements.txt
RUN pip3 install git+https://github.com/QwenLM/Qwen3-TTS.git

COPY backend/ /app/backend/

EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**使用 GPU 运行：**
```bash
docker run --gpus all -p 8000:8000 \
  -v voicebox-data:/app/data \
  voicebox:cuda
```

**使用 GPU 的 Docker Compose：**
```yaml
services:
  voicebox:
    image: voicebox:cuda
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
```

### AMD GPU（ROCm）- 实验性

**Dockerfile：**
```dockerfile
FROM rocm/dev-ubuntu-22.04:6.0

# 安装 Python
RUN apt-get update && apt-get install -y \
    python3.11 python3-pip git ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 安装支持 ROCm 的 PyTorch
COPY backend/requirements.txt .
RUN pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.0

# 安装其他依赖
RUN pip3 install -r requirements.txt
RUN pip3 install git+https://github.com/QwenLM/Qwen3-TTS.git

# 设置 ROCm 环境变量
ENV HSA_OVERRIDE_GFX_VERSION=10.3.0
ENV ROCM_PATH=/opt/rocm

COPY backend/ /app/backend/

EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**使用 AMD GPU 运行：**
```bash
docker run --device=/dev/kfd --device=/dev/dri \
  --group-add video --ipc=host --cap-add=SYS_PTRACE \
  --security-opt seccomp=unconfined \
  -p 8000:8000 -v voicebox-data:/app/data \
  voicebox:rocm
```

**注意：** ROCm 支持因 GPU 型号而异。在 Linux 上效果最佳。请参阅 [AMD ROCm 文档](https://rocm.docs.amd.com) 了解兼容性。

## 卷挂载

### 必需卷

```bash
docker run -v voicebox-data:/app/data \           # 配置文件、生成内容、历史记录
           -v huggingface-cache:/root/.cache/huggingface \  # 下载的模型
           -p 8000:8000 voicebox
```

### 开发卷挂载

用于支持热重载的开发环境：

```bash
docker run -v $(pwd)/backend:/app/backend \       # 实时代码更改
           -v voicebox-data:/app/data \
           -e RELOAD=true \
           -p 8000:8000 voicebox
```

### 自定义模型存储

使用外部模型目录：

```bash
docker run -v /path/to/models:/models \
           -e MODELS_DIR=/models \
           -v voicebox-data:/app/data \
           -p 8000:8000 voicebox
```

## 环境变量

通过环境变量配置 Voicebox：

```bash
docker run -e TTS_MODE=local \
           -e WHISPER_MODE=openai-api \
           -e OPENAI_API_KEY=sk-... \
           -e GPU_MEMORY_FRACTION=0.8 \
           -e LOG_LEVEL=info \
           -p 8000:8000 voicebox
```

### 可用变量

| 变量 | 默认值 | 描述 |
|----------|---------|-------------|
| `TTS_MODE` | `local` | TTS 提供者：`local`、`remote` |
| `TTS_REMOTE_URL` | - | 远程 TTS 服务器的 URL |
| `WHISPER_MODE` | `local` | Whisper 提供者：`local`、`openai-api`、`remote` |
| `WHISPER_REMOTE_URL` | - | 远程 Whisper 服务器的 URL |
| `OPENAI_API_KEY` | - | OpenAI API 密钥（如果使用 OpenAI Whisper） |
| `GPU_MEMORY_FRACTION` | `0.9` | 要使用的 GPU 内存比例（0.0-1.0） |
| `DATA_DIR` | `/app/data` | 配置文件/生成内容的目录 |
| `MODELS_DIR` | `/app/models` | 本地模型的目录 |
| `LOG_LEVEL` | `info` | 日志级别：`debug`、`info`、`warning`、`error` |
| `RELOAD` | `false` | 为开发环境启用热重载 |

## 完整的 Docker Compose 示例

### 生产部署

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  voicebox:
    image: ghcr.io/jamiepine/voicebox:latest-cuda
    container_name: voicebox
    restart: unless-stopped
    ports:
      - "8000:8000"
    volumes:
      - voicebox-data:/app/data
      - huggingface-cache:/root/.cache/huggingface
    environment:
      - TTS_MODE=local
      - WHISPER_MODE=local
      - GPU_MEMORY_FRACTION=0.8
      - LOG_LEVEL=info
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

volumes:
  voicebox-data:
    driver: local
  huggingface-cache:
    driver: local
```

运行：
```bash
docker compose -f docker-compose.prod.yml up -d
```

### 开发环境设置

```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  voicebox:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app/backend:ro
      - voicebox-data:/app/data
      - huggingface-cache:/root/.cache/huggingface
    environment:
      - RELOAD=true
      - LOG_LEVEL=debug
      - TTS_MODE=local
    command: uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  voicebox-data:
  huggingface-cache:
```

### 多服务栈

包含反向代理和监控的完整栈：

```yaml
# docker-compose.stack.yml
version: '3.8'

services:
  # 主 Voicebox 应用
  voicebox:
    image: ghcr.io/jamiepine/voicebox:latest-cuda
    restart: unless-stopped
    volumes:
      - voicebox-data:/app/data
      - huggingface-cache:/root/.cache/huggingface
    environment:
      - TTS_MODE=local
      - WHISPER_MODE=local
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # Nginx 反向代理
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - voicebox

  # Prometheus 监控（可选）
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus-data:/prometheus

volumes:
  voicebox-data:
  huggingface-cache:
  prometheus-data:
```

## 云部署

### AWS EC2

1. **启动 GPU 实例**（g4dn.xlarge 或 p3.2xlarge）
2. **安装 Docker + nvidia-docker：**
   ```bash
   # Amazon Linux 2
   sudo yum install -y docker
   sudo systemctl start docker
   distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
   curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
   curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
     sudo tee /etc/apt/sources.list.d/nvidia-docker.list
   sudo apt-get update && sudo apt-get install -y nvidia-docker2
   sudo systemctl restart docker
   ```
3. **部署：**
   ```bash
   docker run --gpus all -d -p 80:8000 \
     -v voicebox-data:/app/data \
     --restart unless-stopped \
     ghcr.io/jamiepine/voicebox:latest-cuda
   ```

### DigitalOcean

使用 GPU Droplet + Docker：

```bash
# 通过 CLI 创建 droplet
doctl compute droplet create voicebox \
  --size gpu-h100x1-80gb \
  --image ubuntu-22-04-x64 \
  --region nyc3

# SSH 并部署
ssh root@<droplet-ip>
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
docker run --gpus all -d -p 80:8000 voicebox:cuda
```

### Google Cloud Run（仅 CPU）

```bash
# 构建并推送
docker build -t gcr.io/your-project/voicebox .
docker push gcr.io/your-project/voicebox

# 部署到 Cloud Run
gcloud run deploy voicebox \
  --image gcr.io/your-project/voicebox \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2 \
  --port 8000
```

### Fly.io

创建 `fly.toml`：
```toml
app = "voicebox"

[build]
  image = "ghcr.io/jamiepine/voicebox:latest"

[[services]]
  http_checks = []
  internal_port = 8000
  protocol = "tcp"

  [[services.ports]]
    port = 80
    handlers = ["http"]

  [[services.ports]]
    port = 443
    handlers = ["tls", "http"]

[mounts]
  source = "voicebox_data"
  destination = "/app/data"
```

部署：
```bash
fly launch
fly deploy
```

## 故障排除

### 未检测到 GPU

**检查 NVIDIA Docker：**
```bash
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

如果失败，请重新安装 nvidia-docker2。

**检查 AMD ROCm：**
```bash
docker run --rm --device=/dev/kfd --device=/dev/dri rocm/dev-ubuntu-22.04:6.0 rocminfo
```

### 权限错误

容器无法写入卷：
```bash
# 修复权限
docker run --user $(id -u):$(id -g) -v $(pwd)/data:/app/data voicebox
```

### 内存不足

减少 GPU 内存使用：
```bash
docker run -e GPU_MEMORY_FRACTION=0.5 voicebox
```

或者使用仅 CPU 模式：
```bash
docker run -e DEVICE=cpu voicebox
```

### 模型下载失败

确保 HuggingFace 缓存可写：
```bash
docker run -v huggingface-cache:/root/.cache/huggingface voicebox
```

或者使用主机缓存：
```bash
docker run -v ~/.cache/huggingface:/root/.cache/huggingface voicebox
```

### 端口已被占用

更改主机端口：
```bash
docker run -p 8080:8000 voicebox  # 使用端口 8080 代替
```

## 安全最佳实践

### 1. 不要以 Root 用户运行

在 Dockerfile 中创建非 root 用户：
```dockerfile
RUN useradd -m -u 1000 voicebox
USER voicebox
```

### 2. 使用 Secrets 存储 API 密钥

不要将 API 密钥放在 docker-compose.yml 中：

```bash
# 使用 Docker secrets
echo "sk-your-key" | docker secret create openai_key -

docker service create \
  --secret openai_key \
  -e OPENAI_API_KEY_FILE=/run/secrets/openai_key \
  voicebox
```

### 3. 网络隔离

对多容器设置使用内部网络：

```yaml
services:
  voicebox:
    networks:
      - internal
  nginx:
    networks:
      - internal
      - external
    ports:
      - "80:80"

networks:
  internal:
    internal: true
  external:
```

### 4. 资源限制

防止资源耗尽：

```yaml
services:
  voicebox:
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
        reservations:
          cpus: '2'
          memory: 4G
```

## 性能调优

### GPU 内存管理

```bash
# 使用 80% 的 GPU（默认 90%）
docker run -e GPU_MEMORY_FRACTION=0.8 voicebox

# 允许 GPU 内存增长（防止 OOM）
docker run -e TF_FORCE_GPU_ALLOW_GROWTH=true voicebox
```

### 模型缓存

预先下载模型到卷：

```bash
# 首先下载模型
docker run --rm -v huggingface-cache:/root/.cache/huggingface \
  voicebox python -c "
from transformers import WhisperProcessor, WhisperForConditionalGeneration
WhisperProcessor.from_pretrained('openai/whisper-base')
WhisperForConditionalGeneration.from_pretrained('openai/whisper-base')
"

# 然后正常运行
docker run -v huggingface-cache:/root/.cache/huggingface voicebox
```

### 多工作进程设置

使用 uvicorn 工作进程以获得更好的吞吐量：

```dockerfile
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

## 监控

### 健康检查

内置健康检查端点：
```bash
curl http://localhost:8000/health
```

Docker 健康检查：
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
```

### Prometheus 指标

添加指标导出器：
```python
# backend/main.py
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

然后使用 Prometheus 抓取 `/metrics`。

### 日志

查看容器日志：
```bash
docker logs -f voicebox

# 或者使用 compose
docker compose logs -f voicebox
```

## 后续步骤

- [ ] 将官方镜像发布到 GitHub Container Registry
- [ ] 添加 Kubernetes Helm charts
- [ ] 创建 Docker Desktop 扩展
- [ ] 添加自动化漏洞扫描
- [ ] 支持 ARM64 构建（适用于 Raspberry Pi / Apple Silicon）

## 贡献

帮助改进 Docker 支持：
1. 在不同平台上测试（AMD GPU、ARM64 等）
2. 提交 Dockerfile 优化
3. 分享部署配置
4. 报告问题：[GitHub Issues](https://github.com/jamiepine/voicebox/issues)

## 资源

- [Docker 文档](https://docs.docker.com)
- [NVIDIA Container Toolkit](https://github.com/NVIDIA/nvidia-docker)
- [AMD ROCm Docker](https://rocm.docs.amd.com/projects/install-on-linux/en/latest/how-to/docker.html)
- [Docker Compose 参考](https://docs.docker.com/compose/compose-file/)