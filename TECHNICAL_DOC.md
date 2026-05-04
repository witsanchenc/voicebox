# VoiceBox 项目技术文档

## 1. 项目概述

**VoiceBox** 是一款开源的本地语音克隆与 TTS（文本转语音）桌面应用，版本 v0.5.0。
由 [jamiepine](https://github.com/jamiepine/voicebox) 开发，GitHub 用户名 witsanchenc。

核心能力：
- 语音克隆（Voice Cloning）：从参考音频克隆任意说话人的声音
- 文本转语音（TTS）：使用多种引擎生成高质量语音
- 语音转文字（STT/Whisper）：录制或上传音频进行转写
- 语音捕获（Capture）：Push-to-Talk / Toggle-to-Talk 实时录音
- 语音人格（Personality）：为 TTS 输出添加角色化表达
- 故事编辑器（Stories）：多段对话编排与批量生成
- 音频效果链（Effects）：后处理音频效果
- MCP Server：与 Claude Code、Cursor 等 AI Agent 集成
- Docker 部署：支持无 GPU 的服务端部署

---

## 2. 技术栈

### 2.1 后端（Python）

| 组件 | 技术 |
|------|------|
| Web 框架 | FastAPI + Uvicorn |
| 数据库 | SQLAlchemy（SQLite） |
| 语音合成引擎 | Qwen3-TTS, Chatterbox, LuxTTS, TADA, Kokoro |
| 语音识别引擎 | OpenAI Whisper（MLX / PyTorch） |
| LLM 引擎 | Qwen3 LLM |
| GPU 加速 | CUDA / ROCm / MPS / MLX / Intel XPU |
| MCP 协议 | FastMCP (Streamable HTTP) |

### 2.2 前端（TypeScript / React）

| 组件 | 技术 |
|------|------|
| 桌面应用 | Tauri v2（Rust + WebView） |
| UI 框架 | React 18 + TypeScript |
| 构建工具 | Vite |
| 路由 | TanStack Router |
| 状态管理 | Zustand + TanStack Query |
| UI 组件库 | Radix UI + Tailwind CSS |
| 动画 | Framer Motion |
| 音频可视化 | WaveSurfer.js |
| 国际化 | i18next |
| 图标 | Lucide React |

### 2.3 Landing 页

| 组件 | 技术 |
|------|------|
| 框架 | Next.js 16 |
| 样式 | Tailwind CSS |
| 部署 | Nixpacks (Railway/Render) |

### 2.4 文档站

| 组件 | 技术 |
|------|------|
| 框架 | Fumadocs (MDX) |
| API 文档 | OpenAPI 自动生成 |

---

## 3. 项目结构

```
voicebox/
├── app/                    # Tauri 桌面应用前端（React + Vite）
│   ├── src/
│   │   ├── components/     # UI 组件（约 60+ 个）
│   │   │   ├── ServerTab/       # 服务器设置页
│   │   │   ├── VoicesTab/       # 声音配置页
│   │   │   ├── CapturesTab/     # 捕获管理页
│   │   │   ├── StoriesTab/      # 故事编辑页
│   │   │   ├── EffectsTab/      # 音效编辑页
│   │   │   ├── ModelsTab/       # 模型管理页
│   │   │   ├── Generation/      # 语音生成面板
│   │   │   ├── VoiceProfiles/   # 声音档案管理
│   │   │   ├── AudioPlayer/     # 音频播放器
│   │   │   ├── DictateWindow/   # 听写窗口（浮动）
│   │   │   └── ui/              # 基础 UI 组件（Radix）
│   │   ├── stores/         # Zustand 状态管理
│   │   ├── hooks/          # 自定义 Hooks
│   │   ├── lib/            # 工具库、API 客户端、常量
│   │   ├── platform/       # 平台检测（Tauri vs Web）
│   │   └── router.tsx      # TanStack Router 路由配置
│   └── package.json
│
├── web/                    # 纯 Web 版前端（轻量版，Docker 用）
│   └── src/                # React + Vite + Zustand
│
├── tauri/                  # Tauri 壳（Rust）
│   ├── src-tauri/          # Rust 侧代码（窗口管理、系统音频采集等）
│   └── src/                # Tauri 桥接层
│
├── backend/                # Python 后端
│   ├── app.py              # FastAPI 应用工厂 + 生命周期
│   ├── main.py             # 入口（uvicorn 启动）
│   ├── config.py           # 配置管理（数据目录、模型路径）
│   ├── database.py         # SQLAlchemy 数据库模型
│   ├── __init__.py         # 版本号
│   ├── backends/           # TTS/STT/LLM 后端抽象层
│   │   ├── __init__.py     # 后端工厂 + 模型配置注册表
│   │   ├── base.py         # CUDA 兼容性检查
│   │   ├── mlx_backend.py          # MLX（Apple Silicon）后端
│   │   ├── pytorch_backend.py      # PyTorch（CUDA/ROCm/XPU）后端
│   │   ├── qwen_custom_voice_backend.py  # Qwen CustomVoice
│   │   ├── qwen_llm_backend.py    # Qwen3 LLM
│   │   ├── chatterbox_backend.py   # Chatterbox TTS
│   │   ├── chatterbox_turbo_backend.py  # Chatterbox Turbo
│   │   ├── hume_backend.py         # Hume AI TADA
│   │   ├── kokoro_backend.py       # Kokoro TTS
│   │   └── luxtts_backend.py       # LuxTTS
│   ├── routes/             # API 路由（18 个模块）
│   │   ├── health.py       # 健康检查
│   │   ├── profiles.py     # 声音档案 CRUD
│   │   ├── channels.py     # 音频频道
│   │   ├── generations.py  # 语音生成
│   │   ├── history.py      # 生成历史
│   │   ├── transcription.py # 语音转文字
│   │   ├── llm.py          # LLM 推理
│   │   ├── captures.py     # 捕获管理
│   │   ├── stories.py      # 故事管理
│   │   ├── effects.py      # 音效链
│   │   ├── audio.py        # 音频文件服务
│   │   ├── models.py       # 模型下载/加载/卸载
│   │   ├── settings.py     # 设置管理
│   │   ├── tasks.py        # 异步任务队列
│   │   ├── cuda.py         # GPU 信息
│   │   ├── speak.py        # 快速 TTS（SSE 流式）
│   │   ├── mcp_bindings.py # MCP 工具绑定
│   │   └── events.py       # Server-Sent Events
│   ├── services/           # 业务逻辑层
│   │   ├── generation.py   # 语音生成核心逻辑
│   │   ├── transcribe.py   # STT 转写
│   │   ├── llm.py          # LLM 服务
│   │   ├── profiles.py     # 声音档案管理
│   │   ├── captures.py     # 捕获处理
│   │   ├── stories.py      # 故事管理
│   │   ├── effects.py      # 音效处理
│   │   ├── refinement.py   # 转写文本优化（LLM）
│   │   ├── personality.py  # 语音人格
│   │   ├── channels.py     # 频道管理
│   │   ├── history.py      # 历史记录
│   │   ├── settings.py     # 设置服务
│   │   ├── task_queue.py   # 异步任务队列
│   │   ├── cuda.py         # CUDA 管理
│   │   ├── versions.py     # 版本管理
│   │   └── export_import.py # 导入导出
│   ├── utils/              # 工具函数
│   │   ├── audio.py        # 音频加载/处理
│   │   ├── cache.py        # 缓存管理
│   │   ├── capture_chords.py # 快捷键配置
│   │   ├── chunked_tts.py  # 分段 TTS
│   │   ├── effects.py      # 音效工具
│   │   ├── images.py       # 图像处理
│   │   ├── platform_detect.py # 平台检测
│   │   ├── progress.py     # 进度管理
│   │   ├── hf_offline_patch.py # HF 离线补丁
│   │   └── hf_progress.py  # HF 下载进度
│   ├── mcp_server/         # MCP 服务器
│   │   ├── server.py       # FastMCP 服务器
│   │   └── context.py      # 客户端上下文
│   └── tests/              # 测试
│       ├── e2e/            # 端到端测试
│       └── fixtures/       # 测试数据
│
├── landing/                # 官网 Landing 页（Next.js）
│   └── src/
│       ├── app/            # 页面路由
│       └── components/     # 页面组件
│
├── docs/                   # 文档站（Fumadocs）
│   ├── content/docs/       # MDX 文档内容
│   │   ├── overview/       # 功能概览
│   │   ├── developer/      # 开发者文档
│   │   └── api-reference/  # API 参考（自动生成）
│   └── openapi.json        # OpenAPI 规范
│
├── scripts/                # 构建/发布脚本
│   ├── build-server.sh     # 后端打包
│   ├── prepare-release.sh  # 发布准备
│   ├── generate-api.sh     # API 文档生成
│   └── package_cuda.py     # CUDA 打包
│
├── docker-compose.yml      # Docker 编排
├── Dockerfile              # Docker 镜像
├── package.json            # 根 package.json（Bun workspaces）
└── biome.json              # 代码格式化/Lint 配置
```

---

## 4. 核心模块详解

### 4.1 后端抽象层（backends/）

后端采用 **Protocol + 工厂模式**，通过 `__init__.py` 中的 `get_backend_type()` 自动检测平台：
- **MLX**（Apple Silicon）→ `mlx_backend.py`
- **PyTorch**（CUDA/ROCm/XPU）→ `pytorch_backend.py`

每个后端实现统一接口：
```python
class TTSBackend(Protocol):
    async def load_model(model_size) -> None
    async def create_voice_prompt(audio_path, reference_text) -> Tuple[dict, bool]
    async def combine_voice_prompts(audio_paths, reference_texts) -> Tuple[np.ndarray, str]
    async def generate(text, voice_prompt, language, seed, instruct) -> Tuple[np.ndarray, int]
    def unload_model() -> None

class STTBackend(Protocol):
    async def transcribe(audio_path, language, model_size) -> str
```

### 4.2 语音生成流程

```
用户输入文本 → 选择声音档案 → 选择引擎/模型 → 
  1. 加载引擎模型（如需要）
  2. 创建 Voice Prompt（从参考音频提取声纹特征）
  3. 调用 TTS 引擎生成音频数组
  4. 应用效果链（如有）
  5. 保存到 data/generations/
  6. 返回音频 URL + 历史记录
```

### 4.3 捕获（Capture）流程

```
Push-to-Talk 按键触发 → 
  1. Tauri 侧录制系统音频（或麦克风）
  2. 音频发送到后端 POST /captures
  3. librosa 解码音频 → 计算时长
  4. 转码为 WAV（统一格式）
  5. Whisper 模型转写为文本
  6. 存储到数据库 + data/captures/
  7. 可选：LLM refinement 优化转写文本
```

**已知问题**：mlx-audio 的 Whisper 实现对长音频（>30秒）可能只处理第一个片段。
建议将长音频手动切分为 30 秒片段后分别上传。

### 4.4 MCP Server

嵌入在 FastAPI 进程中，挂载于 `/mcp`（Streamable HTTP 传输）。
支持 Claude Code、Cursor、Windsurf 等 MCP 客户端直接调用语音合成和转写。

```json
{
  "mcpServers": {
    "voicebox": {
      "url": "http://127.0.0.1:17493/mcp",
      "headers": { "X-Voicebox-Client-Id": "claude-code" }
    }
  }
}
```

---

## 5. API 路由总览

| 路由前缀 | 功能 | 方法 |
|----------|------|------|
| `/` | 健康检查、版本信息 | GET |
| `/profiles` | 声音档案 CRUD、音频采样管理 | GET/POST/PUT/DELETE |
| `/channels` | 音频频道管理 | GET/POST |
| `/generate` | 语音合成 | POST |
| `/generations/{id}/audio` | 获取生成音频 | GET |
| `/history` | 生成历史列表/详情/删除/统计 | GET/DELETE |
| `/transcribe` | 语音转文字 | POST |
| `/captures` | 捕获管理（上传/列表/转写/优化） | GET/POST |
| `/stories` | 故事管理（CRUD + 批量生成） | GET/POST/PUT/DELETE |
| `/effects` | 音效链管理 | GET/POST |
| `/models` | 模型下载/加载/卸载/状态 | GET/POST |
| `/settings` | 设置读取/更新 | GET/PUT |
| `/tasks` | 异步任务状态查询 | GET |
| `/cuda` | GPU 信息 | GET |
| `/speak` | 快速 TTS（SSE 流式输出） | POST |
| `/mcp` | MCP 服务器端点 | POST |
| `/events` | Server-Sent Events 实时推送 | GET |

---

## 6. 数据存储

### 6.1 目录结构

```
data/
├── voicebox.db          # SQLite 数据库
├── profiles/            # 声音档案音频
│   └── {profile_id}/
│       └── {sample_id}.wav
├── generations/         # 生成的音频文件
│   └── {generation_id}.wav
├── captures/            # 捕获的音频文件
│   └── {capture_id}.wav
├── stories/             # 故事数据
└── cache/               # 缓存
```

### 6.2 数据库模型

- **VoiceProfile**：声音档案（名称、引擎、模型、语言等）
- **AudioSample**：音频采样（属于某个档案，含转写文本）
- **Generation**：生成记录（文本、引擎、模型、音频路径等）
- **Capture**：捕获记录（来源、语言、转写文本、优化文本等）
- **Story**：故事（多段对话编排）
- **StorySegment**：故事段落
- **DBCaptureSettings**：捕获设置
- **DBSettings**：全局设置

---

## 7. 支持的 TTS 引擎

| 引擎 | 模型 | 大小 | 语言 | 特点 |
|------|------|------|------|------|
| Qwen TTS | 1.7B / 0.6B | 3.5GB / 1.2GB | 10 种语言 | 高质量，MLX/PyTorch |
| Qwen CustomVoice | 1.7B / 0.6B | 同上 | 10 种语言 | 支持 instruct 指令控制 |
| Chatterbox | Multilingual | 3.2GB | 20+ 语言 | ResembleAI，多语言 |
| Chatterbox Turbo | English | 1.5GB | 英语 | 快速，支持标签 |
| TADA | 1B / 3B-ML | 4GB / 8GB | 英语/多语言 | Hume AI |
| Kokoro | 82M | 350MB | 8 种语言 | 轻量，CPU 友好 |
| LuxTTS | Default | 300MB | 英语 | 极快，CPU 友好 |

### STT 引擎

| 模型 | HF 仓库 |
|------|----------|
| whisper-base | openai/whisper-base |
| whisper-small | openai/whisper-small |
| whisper-medium | openai/whisper-medium |
| whisper-large | openai/whisper-large-v3 |
| whisper-turbo | openai/whisper-large-v3-turbo |

---

## 8. 构建与部署

### 8.1 开发环境

```bash
# 依赖
bun install

# 启动后端
bun run dev:server

# 启动桌面应用（Tauri dev）
bun run dev

# 启动 Web 版
bun run dev:web
```

### 8.2 Docker 部署

```bash
docker compose up -d
# 服务运行在 127.0.0.1:17493
```

资源配置：4 CPU / 8GB 内存上限。

### 8.3 打包发布

```bash
bun run build        # 构建 Tauri 应用
bun run build:release  # 准备发布
bun run build:server   # 打包后端
```

### 8.4 环境变量

| 变量 | 说明 |
|------|------|
| `VOICEBOX_MODELS_DIR` | 自定义模型下载路径 |
| `VOICEBOX_CORS_ORIGINS` | 额外的 CORS 来源（逗号分隔） |
| `HSA_OVERRIDE_GFX_VERSION` | AMD GPU 版本（自动设置） |
| `LOG_LEVEL` | 日志级别 |
| `NUMBA_CACHE_DIR` | Numba 缓存目录 |
| `HF_HUB_CACHE` | HuggingFace 模型缓存路径 |

---

## 9. 代码规模

| 语言 | 文件数 | 代码行数 |
|------|--------|----------|
| Python | ~50 | ~22,900 行 |
| TypeScript/TSX | ~100 | ~36,700 行 |
| **合计** | **~150** | **~59,600 行** |

---

## 10. 关键设计决策

1. **双前端架构**：`app/`（Tauri 桌面版，功能完整）+ `web/`（轻量 Web 版，Docker 用）
2. **后端协议抽象**：MLX 和 PyTorch 通过 Protocol 接口统一，自动按平台选择
3. **异步任务队列**：长耗时操作（模型下载、批量生成）通过后台任务处理
4. **MCP 嵌入**：MCP Server 与 REST API 共享同一进程，减少资源开销
5. **声音档案系统**：每个档案可包含多个采样，支持拖拽排序、转写关联
6. **效果链**：生成后的音频可经过多级效果处理（均衡器、压缩等）

---

## 11. 已知问题

1. **mlx-audio Whisper 长音频 bug**：超过 30 秒的音频可能只转写第一个片段
   - 临时方案：手动用 ffmpeg 切分为 30 秒片段
2. **PyInstaller 打包 bug**：TTS 模型在 bundle 中加载崩溃（Issue #606）
   - 临时方案：从源码运行（~/start_voicebox.sh）
3. **端口复用**：Tauri 应用会检测 17493 端口是否已有服务，复用之
