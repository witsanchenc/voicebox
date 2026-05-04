# Voicebox Backend

FastAPI 服务器，支持语音克隆、语音生成和音频处理。可作为 Tauri 侧边程序本地运行，或通过 `python -m backend.main` 独立运行。

## 运行

```bash
# 通过 justfile 运行（推荐）
just dev:server

# 独立运行
python -m backend.main --host 127.0.0.1 --port 17493

# 使用自定义数据目录
python -m backend.main --data-dir /path/to/data
```

服务器在首次启动时自动初始化 SQLite 数据库。模型在首次使用时从 HuggingFace 下载。

## 架构

```
backend/
  app.py                  # FastAPI 应用工厂，CORS，生命周期事件
  main.py                 # 入口点（导入应用，运行 uvicorn）
  config.py               # 数据目录路径和配置
  models.py               # Pydantic 请求/响应模式
  server.py               # Tauri 侧边程序启动器，父进程看门狗

  routes/                 # 轻量 HTTP 处理器 — 验证、委托、响应格式化
  services/               # 业务逻辑、CRUD、编排
  backends/               # TTS/STT 引擎实现（MLX、PyTorch 等）
  database/               # ORM 模型、会话管理、迁移、种子数据
  utils/                  # 共享工具（音频、效果、缓存、进度追踪）
```

### 请求流程

```
HTTP 请求
  -> routes/        （验证输入，解析参数）
  -> services/      （业务逻辑，数据库查询，编排）
  -> backends/      （TTS/STT 推理）
  -> utils/         （音频处理，效果，缓存）
```

路由处理器有意保持轻量。它们验证输入，委托给服务函数，并格式化响应。所有业务逻辑位于 `services/` 中。

### 关键模块

**services/generation.py** — 单一的 `run_generation()` 函数，处理所有三种生成模式（generate（生成）、retry（重试）、regenerate（重新生成））。管理模型加载、语音提示创建、分块推理、归一化、效果和版本持久化。

**services/task_queue.py** — 串行生成队列。确保一次只运行一个 GPU 推理。后台任务被追踪以防止垃圾回收。

**backends/__init__.py** — 协议定义（`TTSBackend`、`STTBackend`）、模型配置注册表和工厂函数。添加新引擎意味着实现协议并注册配置条目。

**backends/base.py** — 所有引擎实现共享的工具：HuggingFace 缓存检查、设备检测、语音提示组合、进度追踪。

**database/** — SQLAlchemy ORM 模型，带有用于向后兼容的重新导出 `__init__.py`。迁移在启动时自动运行。

### 后端选择

服务器在启动时检测最佳推理后端：

| 平台 | 后端 | 加速 |
|----------|---------|-------------|
| macOS（Apple Silicon） | MLX | Metal / Neural Engine |
| Windows / Linux（NVIDIA） | PyTorch | CUDA |
| Linux（AMD） | PyTorch | ROCm |
| Intel Arc | PyTorch | IPEX / XPU |
| Windows（任意 GPU） | PyTorch | DirectML |
| 任意 | PyTorch | CPU 回退 |

检测由 `utils/platform_detect.py` 处理。两个后端实现相同的 `TTSBackend` 协议，因此 API 层与引擎无关。

## API

按领域组织的 90 个端点。服务器运行时，完整的交互式文档可在 `http://localhost:17493/docs` 获取。

| 领域 | 前缀 | 描述 |
|--------|--------|-------------|
| 健康检查 | `/`, `/health` | 服务器状态、GPU 信息、文件系统检查 |
| 配置文件 | `/profiles` | 语音配置文件 CRUD、样本、头像、导入/导出 |
| 频道 | `/channels` | 音频频道管理和语音分配 |
| 生成 | `/generate` | TTS 生成、重试、重新生成、状态 SSE |
| 历史 | `/history` | 生成历史、搜索、收藏、导出 |
| 转录 | `/transcribe` | 基于 Whisper 的音频转文本 |
| 故事 | `/stories` | 多轨时间线编辑器、音频导出 |
| 效果 | `/effects` | 效果预设、预览、版本管理 |
| 音频 | `/audio`, `/samples` | 音频文件服务 |
| 模型 | `/models` | 加载、卸载、下载、迁移、状态 |
| 任务 | `/tasks`, `/cache` | 活跃任务追踪、缓存管理 |
| CUDA | `/backend/cuda-*` | CUDA 二进制文件下载和管理 |

### 快速示例

```bash
# 生成语音
curl -X POST http://localhost:17493/generate \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world", "profile_id": "...", "language": "en"}'

# 列出配置文件
curl http://localhost:17493/profiles

# 流式获取生成状态（SSE）
curl http://localhost:17493/generate/{id}/status
```

## 数据目录

```
{data_dir}/
  voicebox.db             # SQLite 数据库
  profiles/{id}/          # 每个配置文件的语音样本
  generations/            # 生成的音频文件
  cache/                  # 语音提示缓存（内存 + 磁盘）
  backends/               # 下载的 CUDA 二进制文件（如适用）
```

默认位置是操作系统特定的应用数据目录。可通过 `--data-dir` 或 `VOICEBOX_DATA_DIR` 环境变量覆盖。

## 代码质量

代码检查和格式化由 [ruff](https://docs.astral.sh/ruff/) 强制执行，配置在 `pyproject.toml` 中。有关约定，请参阅 `STYLE_GUIDE.md`。

```bash
just check-python       # 代码检查 + 格式检查
just fix-python         # 自动修复代码检查问题 + 重新格式化
just test               # 运行 pytest
```

## 依赖项

运行时依赖项位于 `requirements.txt` 中。macOS 专属的 MLX 依赖项位于 `requirements-mlx.txt` 中。开发工具（ruff、pytest）由 `just setup-python` 自动安装。