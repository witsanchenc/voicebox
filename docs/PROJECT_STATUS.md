# Voicebox 项目状态与路线图

> 最后更新：2026-04-18 | 当前版本：**v0.4.1** | 232 个未解决问题 | 12 个未合并拉取请求

---

## 目录

1. [架构概览](#架构概览)
2. [当前状态](#当前状态)
3. [未合并拉取请求 — 分类与分析](#未合并拉取请求--分类与分析)
4. [未解决问题 — 分类整理](#未解决问题--分类整理)
5. [现有计划文档 — 状态](#现有计划文档--状态)
6. [新模型集成 — 全景概览](#新模型集成--全景概览)
7. [架构瓶颈](#架构瓶颈)
8. [推荐优先级](#推荐优先级)

---

## 架构概览

**Tauri 外壳 (Rust)** 承载一个 **React 前端** (`app/`)，通过 HTTP 在 `localhost:17493` 上与 **FastAPI 后端** (`backend/`) 通信。

后端暴露以下内容：

- **`TTSBackend` 协议**，包含七个具体的引擎实现：
  - Qwen3-TTS（根据平台使用 PyTorch 或 MLX）
  - Qwen CustomVoice（预定义说话人，支持指令）
  - LuxTTS（快速，CPU 友好）
  - Chatterbox Multilingual（23 种语言）
  - Chatterbox Turbo（英语，副语言标签）
  - TADA（1B 英语，3B 多语言，通过 HumeAI）
  - Kokoro 82M（预构建语音，CPU 实时）
- **`STTBackend` 协议**，用于 Whisper（PyTorch 或 MLX-Whisper）
- **Profiles / History / Stories** 服务，用于持久化和时间线编辑

### 关键文件

| 层 | 文件 | 用途 |
|-------|------|---------|
| 后端入口 | `backend/main.py` | FastAPI 应用，所有 API 路由（约 2850 行） |
| TTS 协议 | `backend/backends/__init__.py:32-101` | `TTSBackend` 协议定义 |
| 模型注册表 | `backend/backends/__init__.py:17-29,153-366` | `ModelConfig` 数据类 + 注册表辅助函数 |
| TTS 工厂 | `backend/backends/__init__.py:382-426` | 线程安全的引擎注册表（双重检查锁定） |
| PyTorch TTS | `backend/backends/pytorch_backend.py` | 通过 `qwen_tts` 包实现的 Qwen3-TTS |
| MLX TTS | `backend/backends/mlx_backend.py` | 通过 `mlx_audio.tts` 实现的 Qwen3-TTS |
| LuxTTS | `backend/backends/luxtts_backend.py` | LuxTTS — 快速，CPU 友好 |
| Chatterbox MTL | `backend/backends/chatterbox_backend.py` | Chatterbox Multilingual — 23 种语言 |
| Chatterbox Turbo | `backend/backends/chatterbox_turbo_backend.py` | Chatterbox Turbo — 英语，副语言标签 |
| TADA | `backend/backends/hume_backend.py` | HumeAI TADA — 1B 英语 + 3B 多语言 |
| Kokoro | `backend/backends/kokoro_backend.py` | Kokoro 82M — CPU 实时，预构建语音 |
| Qwen CustomVoice | `backend/backends/qwen_custom_voice_backend.py` | Qwen CustomVoice — 预定义说话人，支持指令 |
| 平台检测 | `backend/platform_detect.py` | Apple Silicon → MLX，否则 → PyTorch |
| API 类型 | `backend/models.py` | Pydantic 请求/响应模型 |
| HF 进度 | `backend/utils/hf_progress.py` | HFProgressTracker（用于下载进度的 tqdm 补丁） |
| 音频工具 | `backend/utils/audio.py` | `trim_tts_output()`，归一化，加载/保存音频 |
| 前端 API | `app/src/lib/api/client.ts` | 手写 fetch 封装 |
| 前端类型 | `app/src/lib/api/types.ts` | TypeScript API 类型 |
| 引擎选择器 | `app/src/components/Generation/EngineModelSelector.tsx` | 共享的引擎/模型下拉菜单 |
| 生成表单 | `app/src/components/Generation/GenerationForm.tsx` | TTS 生成 UI |
| 浮动生成框 | `app/src/components/Generation/FloatingGenerateBox.tsx` | 紧凑型生成 UI |
| 模型管理器 | `app/src/components/ServerSettings/ModelManagement.tsx` | 模型下载/状态/进度 UI |
| GPU 加速 | `app/src/components/ServerSettings/GpuAcceleration.tsx` | CUDA 后端切换 UI |
| 生成表单钩子 | `app/src/lib/hooks/useGenerationForm.ts` | 表单验证 + 提交 |
| 语言常量 | `app/src/lib/constants/languages.ts` | 按引擎划分的语言映射 |

### TTS 生成工作方式（当前流程）

```
POST /generate
  1. 从数据库查找语音配置文件
  2. 从请求中解析引擎（qwen | qwen_custom_voice | luxtts | chatterbox | chatterbox_turbo | tada | kokoro）
  3. 获取后端：get_tts_backend_for_engine(engine)  # 每个引擎的线程安全单例
  4. 检查模型缓存 → 如果缺失，触发后台下载，返回 HTTP 202
  5. 加载模型（懒加载）：tts_backend.load_model(model_size)
  6. 创建语音提示：profiles.create_voice_prompt_for_profile(engine=engine)
       → tts_backend.create_voice_prompt(audio_path, reference_text)
  7. 生成：tts_backend.generate(text, voice_prompt, language, seed, instruct)
  8. 后处理：对 Chatterbox 引擎执行 trim_tts_output()
  9. 保存 WAV → data/generations/{id}.wav
  10. 在 SQLite 中插入历史记录
  11. 返回 GenerationResponse
```

---

## 当前状态

### 已发布功能（v0.4.x）

**v0.3.0 以来的新增功能：**
- Kokoro 82M TTS 引擎 + 语音配置文件类型系统（PR #325）
- Qwen CustomVoice 预设引擎 — 预定义说话人，支持指令（PR #328）
- Intel Arc (XPU) GPU 支持（PR #320）
- Blackwell GPU (sm_120) CUDA 支持（PR #401）
- 生成取消流程（PR #444）
- 前端质量门禁 + TypeScript 强化（PR #418）
- macOS Intel (x86_64) PyTorch 兼容性（PR #416）
- 冻结二进制导入修复，针对 Kokoro / Chatterbox Multilingual / scipy / transformers（PR #438）
- Linux PipeWire/PulseAudio 监听器检测（PR #457）
- Windows 上关闭 GUI 后服务器保持运行（PR #402）
- 启动时 GPU 架构兼容性警告（捕获不支持的 PyTorch 构建）
- cpal Stream 播放可靠性（PR #405），片段分割稳定性（PR #403）
- 冻结二进制中 numpy 2.x 导致的 torch.from_numpy 崩溃（PR #361）
- 异步 CUDA 下载锁（PR #428），NUMBA_CACHE_DIR 环境变量（PR #425）
- "清除失败" 历史记录按钮（PR #412）
- 外部服务器 GUI 启动 + 数据刷新（PR #319）
- 强制离线模式加载缓存的 Qwen/Whisper 模型（PR #318）
- macOS 11 ScreenCaptureKit 启动崩溃修复（PR #424）

**核心 TTS（累计）：**
- Qwen3-TTS 语音克隆（1.7B 和 0.6B 模型，MLX + PyTorch）
- Qwen CustomVoice（预设说话人，指令）
- LuxTTS — 快速、CPU 友好的英语 TTS（PR #254）
- Chatterbox Multilingual — 23 种语言，包括希伯来语（PR #257）
- Chatterbox Turbo — 副语言标签，低延迟英语（PR #258）
- HumeAI TADA — 1B 英语 + 3B 多语言（PR #296）
- Kokoro 82M — CPU 实时，8 种语言，Apache 2.0（PR #325）
- 多引擎架构，带线程安全后端注册表（PR #254）
- 分块 TTS 生成 — 引擎无关，移除约 500 字符限制（PR #266）
- 异步生成队列（PR #269）
- 后处理音频效果系统（PR #271）
- 语音配置文件类型系统（预设 vs 克隆，引擎兼容性门控）
- 集中式 `ModelConfig` 注册表 — 无需按引擎分发映射
- 共享的 `EngineModelSelector` 组件

**基础设施（累计）：**
- 通过二进制下载实现 CUDA 后端切换（PR #252），cu128 升级（PR #316），Blackwell/sm_120（PR #401）
- CUDA 后端拆分为独立版本化的服务器 + 库归档（PR #298）
- Intel Arc XPU 支持（PR #320）
- Docker + Web 部署（PR #161）
- 后端重构：模块化架构、风格指南、工具（PR #285）
- 设置大修：路由子标签、服务器日志、更新日志、关于页面（PR #294）
- Windows 支持：CUDA 检测、跨平台 justfile、服务器生命周期（PR #272, #402）
- 通过 pactl 监听器检测实现 Linux 音频捕获（PR #457）
- macOS Intel x86_64 兼容性（PR #416）
- 支持多样本的语音配置文件
- 故事编辑器（多轨 DAW 时间线）
- Whisper 转录（base、small、medium、large、turbo 变体）
- 模型管理 UI，带内联下载进度 + 文件夹迁移（PR #268）
- 下载取消/清除 UI，带错误面板（PR #238）
- 生成历史记录，带缓存和取消功能（PR #444）
- 流式生成端点（仅 MLX）
- 音频播放器冻结修复 + UX 改进（PR #293）
- CORS 限制为已知的本地源（PR #88）

### 已放弃 / 积压的集成

| 模型 | PR / 分支 | 原因 |
|-------|-------------|--------|
| **CosyVoice2/3** | PR #311 | 输出质量太差。依赖项繁重，无 PyPI，需要 5 个以上的适配层。应关闭 PR。 |
| **VoxCPM 1.5 / VoxCPM2** | `voicebox-new-models` 研究（2026-04-18） | **已积压。** 详见下方分析。 |

#### VoxCPM — 评估说明（2026-04-18）

**项目：** [OpenBMB/VoxCPM](https://github.com/OpenBMB/VoxCPM) — 无分词器 TTS，2B 参数（VoxCPM2），端到端扩散自回归架构，30 种语言，48 kHz 输出，Apache 2.0，`pip install voxcpm`。

**为何看起来有趣：**
- 干净的 PyPI 安装（`pip install voxcpm`）
- Apache 2.0 — 商业安全
- 通过 `reference_wav_path` 实现语音克隆，可选 `prompt_wav_path` + `prompt_text` 实现"终极"克隆
- 通过 `generate_streaming()` 实现流式 API
- 零样本克隆 + 通过文本中的括号前缀实现风格控制（`(slightly faster, cheerful tone)...`）
- 根据演示，输出质量相对较高

**为何我们将其积压：**
- **实际上仅限 CUDA。** README 声明 `CUDA ≥ 12.0` 是硬性要求。源代码的 `from_pretrained(device=None|"auto")` 声称"优先使用 CUDA，然后是 MPS，最后是 CPU"，但实际上：
  - **MPS（Apple Silicon）上游损坏** — OpenBMB/VoxCPM 的 issue #232（`NotImplementedError: Output channels > 65536 not supported at the MPS device`）和 #248（M3 Mac 上的 `IndexError`）均未解决。
  - **Python 包不支持 CPU** — issue #256 显示 `voxcpm --device cpu` 被拒绝，提示 `unrecognized arguments`。唯一的 CPU 路径是第三方 **VoxCPM.cpp** GGML 引擎，这是一个独立的生态系统项目，而非 `pip install voxcpm`。
  - **macOS 源码安装失败** — issue #233 未解决。
- 需要在 UI 中进行仅 CUDA 的门控（`ModelConfig` 上新增 `requires_cuda` 标志，在 `ModelManagement.tsx` / `EngineModelSelector.tsx` 中显示锁定图标 + "需要 NVIDIA GPU"），并在 `load_model()` 处添加硬错误作为安全网。可行，但会引入当前任何其他引擎都不存在的头等平台门控。
- Voicebox 的用户群偏向 Apple Silicon（MLX 是主要后端）。发布一个仅 CUDA 的模型会开创一个先例，需要单独的范围界定讨论（参见 issue #419 引擎膨胀、#420 平台层级、PR #465）。

**什么会改变决定：**
- 上游修复 MPS 崩溃（关注 issue #232、#248）。
- 我们将"实验性 / 仅 CUDA"引擎层级定义为 issue #419 / PR #465 的一部分，并决定在非 NVIDIA 平台上隐藏引擎是可以接受的。
- VoxCPM.cpp 成熟为我们可以封装的可行的 CPU 路径（目前是独立项目，C++/GGML，可用性不明确）。

**如果恢复集成，其形态：** 零样本克隆自然映射到 Chatterbox 风格的后端（在语音提示字典中存储 `ref_audio` + `ref_text` 路径，在生成时处理）。估计 `voxcpm_backend.py` 约 250 行 + 一个 `ModelConfig` 条目 + 在 `backends/__init__.py` 中注册引擎。前端 UI 门控是更大的工作量。

### 进行中的工作

| 功能 | 分支/PR | 状态 |
|---------|-----------|--------|
| 平台支持层级 | PR #465, issue #420 | 定义一级（支持）vs 二级（社区）平台 |
| 引擎膨胀清理 | issue #419 | 头等 vs 实验性 TTS 后端的区分 |
| 前端技术债务清理 | issue #421 | 在门控 CI 之前处理 Biome + a11y 债务 |
| Docker 注册表自动发布 | PR #463, issue #453 | 标签推送时发布 ghcr.io 镜像 |
| 新模型研究 | `voicebox-new-models` 分支 | 评估 Fish Speech、XTTS-v2、Pocket TTS、VibeVoice、Fish Audio S2、index-tts2 |

### TTS 引擎对比

| 引擎 | 模型名称 | 配置文件类型 | 语言 | 大小 | 关键特性 | 指令支持 |
|--------|-----------|--------------|-----------|------|-------------|-----------------|
| Qwen3-TTS 1.7B | `qwen-tts-1.7B` | 克隆 | 10（中、英、日、韩、德、法、俄、葡、西、意） | ~3.5 GB | 最高质量，语音克隆 | 无（基础模型无指令路径） |
| Qwen3-TTS 0.6B | `qwen-tts-0.6B` | 克隆 | 10 | ~1.2 GB | 更轻量，更快 | 无 |
| Qwen CustomVoice 1.7B | `qwen-custom-voice-1.7B` | 预设 | 10 | ~3.5 GB | 预定义说话人，指令支持 | **是** |
| Qwen CustomVoice 0.6B | `qwen-custom-voice-0.6B` | 预设 | 10 | ~1.2 GB | 预定义说话人，指令支持 | **是** |
| LuxTTS | `luxtts` | 克隆 | 英语 | ~300 MB | CPU 友好，48 kHz，快速 | 无 |
| Chatterbox | `chatterbox-tts` | 克隆 | 23（包括希伯来语、阿拉伯语、印地语等） | ~3.2 GB | 零样本克隆，多语言 | 部分 — `exaggeration` 浮点数（0-1） |
| Chatterbox Turbo | `chatterbox-turbo` | 克隆 | 英语 | ~1.5 GB | 副语言标签（[laugh]、[cough]），350M 参数，低延迟 | 部分 — 仅内联标签 |
| TADA 1B | `tada-1b` | 克隆 | 英语 | ~4 GB | HumeAI 语音-语言模型，700 秒以上连贯音频 | 无 |
| TADA 3B Multilingual | `tada-3b-ml` | 克隆 | 10（英、阿、中、德、西、法、意、日、波、葡） | ~8 GB | 多语言，文本-声学双重对齐 | 无 |
| Kokoro 82M | `kokoro` | 预设 | 8（英、西、法、印、意、葡、日、中） | ~350 MB | 82M 参数，CPU 实时，Apache 2.0，预构建语音 | 无 |

### 多引擎架构（已发布）

- **线程安全后端注册表**（`_tts_backends` 字典 + `_tts_backends_lock`），带双重检查锁定
- **按引擎的后端实例** — 每个引擎获得自己的单例，懒加载
- **GenerationRequest 上的引擎字段** — 前端发送 `engine: 'qwen' | 'qwen_custom_voice' | 'luxtts' | 'chatterbox' | 'chatterbox_turbo' | 'tada' | 'kokoro'`
- **按引擎的语言过滤** — 前端的 `ENGINE_LANGUAGES` 映射，后端正则表达式接受所有语言
- **按引擎的语音提示** — `create_voice_prompt_for_profile()` 分派到正确的后端
- **配置文件类型系统** — 预设 vs 克隆配置文件，UI 灰显不兼容的引擎并在选择时自动切换
- **修剪后处理** — 对 Chatterbox 引擎执行 `trim_tts_output()`（剪切尾部静音/幻觉）

### 已知限制

- **HF XET 进度**：通过 `hf-xet`（HuggingFace 的新传输后端）下载的大文件在 tqdm 更新中报告 `n=0`。对于大型 `.safetensors` 文件，即使下载正在进行，进度条也可能看起来卡住。这是已知的上游限制。
- **Chatterbox Turbo 上游令牌错误**：`from_pretrained()` 传递 `token=os.getenv("HF_TOKEN") or True`，如果没有存储的 HF 令牌则会失败。我们的后端通过调用 `snapshot_download(token=None)` + `from_local()` 来解决此问题。
- **chatterbox-tts 必须使用 `--no-deps` 安装**：它固定了 `numpy<1.26`、`torch==2.6.0`、`transformers==4.46.3` — 所有这些都与我们的技术栈不兼容（Python 3.12、torch 2.10、transformers 4.57.3）。子依赖项在 `requirements.txt` 中显式列出。
- **Instruct 参数部分发布**（#224、#303）：Qwen CustomVoice（PR #328）现在通过预定义说话人提供真正的指令支持。其他后端仍然静默丢弃 instruct 字段 — UI 广泛暴露该字段，但大多数引擎忽略它。浮动生成框已打补丁以恢复 CustomVoice 的指令功能（commit `106aec4`）。
- **流式生成**仅适用于 MLX 上的 Qwen。其他引擎使用非流式 `/generate` 端点。
- **dicta-onnx**（希伯来语注音符号）未包含 — 上游 Chatterbox 错误需要 `model_path` 参数，但调用 `Dicta()` 时未提供。希伯来语在没有它的情况下也能正常工作。
- **Blackwell (RTX 50 系列) CUDA**：cu128 + sm_120 内核支持已发布（PR #401、#316），但用户仍然报告 `cudaErrorNoKernelImageForDevice`（#417、#400、#396、#395、#390、#362）— 可能是升级安装上的陈旧 CUDA 二进制文件。需要后续诊断/强制重新下载路径。
- **长文本 50k 字符限制**（#464、#365、#354）：尽管有分块（PR #266），在 GPU 上仍然会触发。分块可靠性需要再次检查。
- **RDNA 3/4 上的 ROCm**（#469）：`HSA_OVERRIDE_GFX_VERSION` 是硬编码的，会损害较新的显卡。
- **`flash-attn is not installed` 警告出现在所有平台上（外观问题，常见用户投诉）**：我们基于 transformer 的引擎（Chatterbox / Qwen）在每次启动时、在每个平台上都会发出 `Warning: flash-attn is not installed. Will only run the manual PyTorch version. Please install flash-attn for faster inference.` — 我们没有在 requirements 中固定 `flash-attn`，因为安装它很脆弱且对版本敏感。回退是 PyTorch SDPA，它在 Ampere+ 上的吞吐量接近 FA2，并且是实际运行的。**按平台的实际情况：** (a) **macOS/Apple Silicon** — FlashAttention 仅限 CUDA，与此无关；MLX 有自己的注意力内核。 (b) **Linux** — `pip install flash-attn --no-build-isolation` 有效，但需要 20 多分钟编译。 (c) **Windows** — 没有官方支持（Dao-AILab README 仍然只说"可能有效"；源码构建在最近的 CUDA/MSVC 上经常失败，issues #1715、#1828、#2395）。Windows 用户可以从 `kingbri1/flash-attention` 或 `bdashore3/flash-attention`（最新 v2.8.3，2025 年 8 月；适用于 CUDA 12.4/12.8、Torch 2.6–2.9、Python 3.10–3.13 的 `win_amd64` wheels）安装社区预构建的 wheels，匹配其确切的 CUDA/Torch/Python 版本，或者使用 WSL2。**值得考虑作为构建时替换的原生 Windows 替代方案：** SageAttention（thu-ml，Apache 2.0，声称比 FA2 快 2–5 倍）和 xformers（官方 Windows wheels）。**我们的行动：** 故障排除文档现已涵盖此内容（参见 `docs/content/docs/overview/troubleshooting.mdx`），并且我们应该考虑在后台导入时通过 `logging.getLogger(...).setLevel(ERROR)` 可选地抑制该警告，因为回退在功能上是可以的。
- **WebAudio 播放因音频会话中断而停止**（#41，加上一个内部复现，即应用程序被后台化足够长时间）：WaveSurfer 的 `AudioContext` 被 macOS 挂起 — 要么是因为另一个应用程序抢占了音频输出，要么是因为 WKWebView 在后台化时限制了资源。`play()` 可以解析，`timeupdate` 仍然可以触发，但没有音频到达输出。只有重新启动应用程序才能修复。**已经尝试过但不起作用的方法：** (a) 将 WaveSurfer 后端从 WebAudio 切换出去 — 引入了更多错误，不是一个选项； (b) 在播放器上重新挂载 hook — 没有帮助，因为新创建的 `AudioContext` 生来就是挂起的，只有在用户手势下才能恢复。PR #293 是之前的局部修复，不涵盖此路径。**接下来要尝试的方法**（尚未尝试 — 通过 grep `AudioPlayer.tsx` 确认）：在播放按钮点击时调用 `wavesurfer.getMediaElement().getGainNode().context.resume()`（点击本身是有效的用户手势），再加上一个 `visibilitychange` + `statechange` 监听器作为双重保障。`ctx.resume()` 模式已经存在于代码库的 `useStoryPlayback.ts:52` 中 — 只是没有连接到主播放器。

---

## 未合并拉取请求 — 分类与分析

### 最近合并的（自上次更新以来 — 2026-03-18 → 2026-04-18）

| PR | 标题 | 合并日期 |
|----|-------|--------|
| **#481** | fix(build): pin transformers in MLX requirements to prevent 5.x upgrade | 2026-04-19 |
| **#470** | fix(api-client): declare moved + errors on migrateModels response type | 2026-04-18 |
| **#457** | fix(linux): use pactl to detect PipeWire/PulseAudio monitor | 2026-04-18 |
| **#450** | docs: clarify paralinguistic tag support in quick start | 2026-04-18 |
| **#447** | fix: delete version rows and files in delete_generations_by_profile | 2026-04-18 |
| **#444** | Fix generation cancellation flow | 2026-04-18 |
| **#440** | fix(paths): strip legacy "data/" prefix when resolving stored paths | 2026-04-18 |
| **#439** | Fix migration dialog hanging when no models are present | 2026-04-18 |
| **#438** | fix(build): repair frozen-binary imports for kokoro/chatterbox-multilingual/scipy/transformers | 2026-04-18 |
| **#433** | fix: warn user when no models to migrate during storage change | 2026-04-18 |
| **#425** | Add NUMBA_CACHE_DIR environment variable | 2026-04-16 |
| **#424** | fix: avoid ScreenCaptureKit launch crash on macOS 11 | 2026-04-16 |
| **#418** | Frontend quality gates + TypeScript hardening | 2026-04-18 |
| **#416** | fix(deps): relax PyTorch requirement for macOS Intel (x86_64) | 2026-04-16 |
| **#412** | feat(history): add "Clear failed" button | 2026-04-16 |
| **#405** | fix: keep cpal Stream alive until playback completes | 2026-04-16 |
| **#403** | fix: prevent intermittent clip splitting failures | 2026-04-16 |
| **#402** | fix: reliably keep server alive after GUI close on Windows | 2026-04-16 |
| **#401** | feat: add Blackwell GPU (sm_120) CUDA support | 2026-04-16 |
| **#394** | fix(history): populate status/error/engine fields from DB row | 2026-04-16 |
| **#384** | Fix: Resolve ModuleNotFoundError in effects service | 2026-04-16 |
| **#361** | fix: torch.from_numpy crash with numpy 2.x in frozen binary | 2026-04-16 |
| **#345** | Fix: "Failed to Save" preset error by resolving backend import path | 2026-03-22 |
| **#344** | fix: include changelog in docker web build | 2026-03-27 |
| **#332** | Fix links in Get Started section of index.mdx | 2026-03-21 |
| **#328** | feat: add Qwen CustomVoice preset engine | 2026-03-27 |
| **#325** | feat: Kokoro 82M TTS engine + voice profile type system | 2026-03-20 |
| **#321** | fix: allows deletion of failed generations | 2026-03-19 |
| **#320** | feat: Intel Arc (XPU) GPU support | 2026-03-21 |
| **#319** | fix: GUI startup with external server + data refresh on server switch | 2026-03-27 |
| **#318** | fix: force offline mode when loading cached models (Qwen TTS & Whisper) | 2026-03-21 |
| **#316** | Upgrade CUDA backend from cu126 to cu128, fix GPU settings UI | 2026-03-18 |

### 当前打开的（12 个 PR）

| PR | 标题 | 状态 | 备注 |
|----|-------|--------|-------|
| **#465** | docs: define tier-1 and tier-2 platform support targets | 社区 PR | 与 issue #420 配对。对范围界定很重要。 |
| **#463** | feat(actions): add docker-registry.yml for automatic ghcr.io publishing | 社区 PR | 与 issue #453 配对。低风险。 |
| **#443** | fix: prevent infinite retry loop in offline mode (#434) | 社区 PR | 修复报告的错误。 |
| **#430** | feat: add MiniMax TTS provider support | 社区 PR | 云 TTS 提供商 — 新方向（外部 API）。是 #331 的超集？ |
| **#331** | feat: add MiniMax Cloud TTS as a built-in engine | 社区 PR | 可能被 #430 取代。去重。 |
| **#311** | feat: add CosyVoice2/3 TTS engine | **关闭** | 已放弃 — 输出质量太差。 |
| **#253** | Enhance speech tokenizer with 48kHz version | 社区 PR | Qwen 分词器升级。仍然值得审查。 |
| **#227** | fix: harden input validation & file safety | 社区 PR | 与 #225（自定义模型）耦合。 |
| **#225** | feat: custom HuggingFace voice model support | 社区 PR | 需要为多引擎架构重做。 |
| **#195** | feat: per-profile LoRA fine-tuning | 草稿 | 复杂。15 个新端点。 |
| **#154** | feat: Audiobook tab | 社区 PR | 分块生成现已发布（#266）。 |
| **#91** | fix: CoreAudio device enumeration | 草稿 | macOS 音频设备处理。 |

---

## 未解决问题 — 分类整理

### GPU / 硬件检测 — 仍然是首要类别

**RTX 50 系列 (Blackwell / sm_120) 集群 — 新增：** #417、#400、#396、#395、#390、#362 都报告 `cudaErrorNoKernelImageForDevice` / "no kernel image available." sm_120 支持已在 PR #401 中发布，cu128 在 PR #316 中发布，但升级安装的用户仍然遇到此问题 — 可能是陈旧的 CUDA 二进制文件。需要一种诊断方法来检测二进制/GPU 架构不匹配并提示重新下载。

**AMD / ROCm — 新增：** #469 `HSA_OVERRIDE_GFX_VERSION` 是硬编码的，会破坏 RDNA 3/4 显卡。#313 在 AMD Ryzen AI Max+ 395 上的 DirectML 无法工作。

**Intel Arc：** PR #320 发布了 XPU 支持 — 可能解决 #119。

**一般 GPU 未检测到（较旧的）：** #368、#310、#330、#324、#326、#355（多 GPU / eGPU）。

**修复路径：** CUDA 后端切换（PR #252）+ cu128（PR #316）+ sm_120（PR #401）+ GPU 架构警告（`73170d0`）都已到位。剩余工作是诊断 + 为二进制文件早于内核更新的用户提供重新下载提示。

### 模型下载

仍然有报告。用户遇到下载卡住、无法恢复、离线模式边缘情况。

**关键问题：** #475（MAC CustomVoice 安装错误）、#449（macOS 无限加载）、#445（无法下载 CustomVoice）、#462（Qwen 即使已加载也需要互联网 — 从 #150 回归）、#434（离线无限重试循环 — PR #443 打开）、#432（存储位置更改在空时挂起 — 部分由 PR #439/#433 修复）、#348（TADA 3B Multilingual 下载失败）、#336（TADA 模型未在应用中列出）、#275（下载时 `No module named 'chatterbox'`）、#304（whisper-base 特征提取器加载错误）、#287（macOS ARM 上新版本的 `check_model_inputs` ImportError）、#181、#180。

**修复路径：** PR #443 解决了无限离线重试问题。CustomVoice 特定的下载失败（#475、#445）需要分类 — 可能与 PR #438 中的冻结二进制导入修复有关。TADA 集群（#336、#348）和 macOS ARM 导入回归（#287、#275、#304）需要专门的分类检查。

**Qwen 0.6B 下载 1.7B 的报告：** **#485**（2026-04-19）、**#423**（macOS M1）、**#329**。最初是一个陈旧的回退错误：当 MLX 支持发布时，`mlx-community/Qwen3-TTS-12Hz-0.6B-Base-bf16` 尚未发布，因此 0.6B 槽位被别名为 1.7B 仓库。0.6B bf16 转换现已上线，`backend/backends/mlx_backend.py` 和 `backend/backends/__init__.py` 都指向它们正确的仓库。Qwen CustomVoice 不受影响 — 它在所有平台上通过 PyTorch 运行，两种大小始终有专用仓库。

### 语言请求（持续进行）

强烈需求：匈牙利语（#479）、印度尼西亚语（#458、#247）、泰语（#455）、孟加拉语（#454）、阿拉伯语（#379）、波斯语（#162）、IndicF5（#339 — 印度语言）、乌克兰语（#109）、中文 UI（#392、#261）。

**修复路径：** Chatterbox Multilingual（PR #257）涵盖阿拉伯语、丹麦语、德语、希腊语、芬兰语、希伯来语、印地语、荷兰语、挪威语、波兰语、瑞典语、斯瓦希里语、土耳其语。仍然缺失：匈牙利语、印度尼西亚语、泰语、孟加拉语、乌克兰语。Issue #411 为 UI i18n 基础提供了一个 PR。

### 新模型请求（增长中）

| Issue | 请求的模型 |
|-------|----------------|
| #478 | CosyVoice3（我们尝试并放弃了 CosyVoice2/3 — 参见 #311） |
| #407, #347 | RVC 风格的语音到语音 / 种子语音转换（STS） |
| #385 | Fish Audio S2 |
| #380 | OmniVoice |
| #370 | index-tts2 |
| #364 | Voxtral-TTS |
| #335 | Faster-Qwen-TTS |
| #346 | 多模型批量请求 |
| #381 | Microsoft MAI 模型 |
| #339 | IndicF5 |
| #226 | GGUF 支持 |
| #172 | VibeVoice |
| #138 | 导出为 ONNX/Piper 格式 |
| #132 | LavaSR（转录） |
| #147 | Facebook Omnilingual ASR |
| #338 | 默认语音 |

多引擎架构使集成变得直接 — 参见 [`content/docs/developer/tts-engines.mdx`](content/docs/developer/tts-engines.mdx)。特定于平台的限制（例如 VoxCPM 仅 CUDA）尚不存在，需要设计。

### 平台范围与质量债务 — 新增类别

本周期提交的意识问题 — 与引擎膨胀和平台层级工作相关。

- **#419** — 引擎膨胀：定义头等 vs 实验性 TTS 后端
- **#420** — 正式化一级 vs 二级平台支持目标（PR #465 打开）
- **#421** — 跟踪并清理前端 Biome + a11y 债务，然后再门控 CI
- **#422** — 代码分割 Web 构建（主包 > 1 MB）

### 长文本 / 分块

尽管分块和队列已合并，仍然有报告。

**关键问题：** #464（尽管有 16 GB VRAM，GPU 上仍有 50k 字符限制 — v0.4.0）、#365（FR：>50k 字符）、#363（智能分块以防止机器人伪影）、#354（50k 限制 v0.3.0）。

**修复路径：** 分块（#266）和队列（#269）已发布。剩余工作是提高/移除 50k 保护并调整分块边界以改善韵律。

### 功能请求（持续进行）

值得注意的：
- **#480** — 对上传录音进行降噪
- **#448** — 非 Qwen 模型的 API（外部集成）
- **#427** — 任务状态控制
- **#407, #347** — 语音到语音 / 音频到音频转换
- **#387** — 下载的生成语音的位置
- **#383** — 将部分参考音频连接到生成的音频中
- **#382** — Lightning.ai 支持
- **#376** — 远程模式
- **#353** — 音频转码
- **#317** — 语音音调控制
- **#189** — "自动"语言选项
- **#173** — 语音语调/抑扬控制
- **#165, #270** — 有声书模式（PR #154 打开）
- **#242** — 种子值固定
- **#228** — 始终使用 0.6B 选项
- **#235** — 微调 Qwen3-TTS 分词器（PR #253 打开）
- **#144** — 复制文本到剪贴板

### 日常维护 / 需要分类

| Issue | 原因 |
|-------|--------|
| **#431**, **#408** | 垃圾信息 — 中文"免费 Claude API"推广。关闭。 |
| **#398** ("Excelente") | 非问题。关闭。 |
| **#357** | 信息性 — 项目在 Awesome MLX 中展示。确认后关闭。 |
| **#374**, **#377** | 版本发布问题，非错误。关闭。 |
| **#306** ("voice model"), **#389** ("New model"), **#473** ("New functionality") | 仅标题问题，无内容。请求详细信息或关闭。 |
| **#309** | 卸载/清理问题。回答并关闭。 |
| **#241** | "如何在 Colab 中使用" — 支持问题，非错误。 |
| **#423** / **#485** / **#329** | 陈旧的 MLX 回退到 1.7B 仓库 — 已修复；0.6B bf16 转换现已上线 `mlx-community`，注册表在两个后端上都指向正确的仓库。 |
| **#336** / **#348** | TADA 下载/注册集群 — 一起分类。 |
| **#287** / **#275** / **#304** | 新版本上的 macOS ARM 导入回归 — 可能是一个根本原因。 |
| **#292**, **#349** | 可能已被合并的 PR（#321/#412 和 #345）修复。验证 + 关闭。 |

**~70 个较旧的问题（#170 之前）未在上面单独分类。** 大多数是长期存在的支持问题或现在已通过多引擎/模型注册表工作解决的问题的重复。专门的积压清理检查已逾期。

### 错误（持续进行）

| 类别 | Issues |
|----------|--------|
| 生成失败 | #476, #467, #452, #459（语音克隆获取错误）, #468（tada-1b 标记为错误）, #437, #300, #301, #282 |
| 音频质量 | #456（v0.4.0 剪辑错误）, #436（情感标签）, #333（音调/回声）, #307（按模型细分）, #340（所有生成都说"www..."） |
| 转录 | #371（每次都失败）, #291（从生成的音频中提取转录） |
| 效果 / 预设 | #349（创建效果预设时"保存失败" — 可能已被合并的 #345 修复） |
| 文件操作 | #477（冻结的 Windows 构建上缺少 spacy_pkuseg 字典）, #472（存储位置更改）, #283（允许更长的文件用于语音创建 + 应用内修剪）, #350（添加样本失败） |
| 历史记录 | #292（无法删除失败的生成 — 可能已被合并的 #321/#412 修复） |
| Windows | #466（安装问题）, #375（WinError 5 访问被拒绝）, #273（端口 8000 冲突）, #201（模型未保持加载状态） |
| Linux | #471（线程安全的 PULSE_SOURCE）, #413（Arch 构建）, #409（Kubuntu 构建）, #351, #341 |
| macOS | #441（较旧的 macOS）, #369（恶意软件标记）, #334（麦克风权限）, #287（`check_model_inputs` ImportError — 回归）, #171（ARM64 二进制文件无法打开） |
| 配置文件/UI | #360（Kokoro 配置文件隐藏其他 — 部分通过自动切换解决）, #299（Win11 上的拖放）, #329（大小选择器状态错误）, #393（重新安装到新目录后加载屏幕卡住） |
| 集成 | #397（SAMMI-bot 422 Unprocessable Entity） |
| 音频播放 / 会话 | **#41**（macOS：另一个应用程序抢占音频输出后 Voicebox 静音；重新启动可恢复）— 参见下方深入分析 |
| 数据库 | #174（sqlite3 IntegrityError） |

---

## 现有计划文档 — 状态

| 文档 | 目标版本 | 状态 | 相关性 |
|----------|---------------|--------|-----------|
| `TTS_PROVIDER_ARCHITECTURE.md` | v0.1.13 | **部分被取代**，由多引擎架构 + CUDA 切换取代 | 核心概念实现方式与计划不同 |
| `CUDA_BACKEND_SWAP.md` | — | **已发布**（PR #252） | CUDA 二进制下载 + 后端重启 |
| `CUDA_BACKEND_SWAP_FINAL.md` | — | **已发布**（PR #252） | 最终实施计划 |
| `EXTERNAL_PROVIDERS.md` | v0.2.0 | **未开始** | 远程服务器支持 |
| `MLX_AUDIO.md` | — | **已发布** | MLX 后端已上线 |
| `DOCKER_DEPLOYMENT.md` | v0.2.0 | **已发布**（PR #161） | Docker + Web 部署 |
| `OPENAI_SUPPORT.md` | v0.2.0 | **未开始** | OpenAI 兼容 API 层 |
| `PR33_CUDA_PROVIDER_REVIEW.md` | — | **参考** | 对原始提供商方法的分析 |

---

## 新模型集成 — 全景概览

### 状态快照（2026-04-18）

| 模型 | 克隆 | 速度 | 采样率 | 语言 | VRAM | 指令 | 跨平台？ | 状态 |
|-------|---------|-------|-------------|-----------|------|----------|-----------------|--------|
| **Qwen3-TTS** | 10 秒零样本 | 中等 | 24 kHz | 10 | 中等 | 无 | MLX + PyTorch | **已发布** |
| **Qwen CustomVoice** | 预设说话人 | 中等 | 24 kHz | 10 | 中等 | **是** | PyTorch | **已发布**（PR #328） |
| **LuxTTS** | 3 秒零样本 | 150x RT, CPU 可 | 48 kHz | 英语 | <1 GB | 无 | 全部 | **已发布**（PR #254） |
| **Chatterbox MTL** | 5 秒零样本 | 中等 | 24 kHz | 23 | 中等 | 部分 — `exaggeration` | CPU/CUDA | **已发布**（PR #257） |
| **Chatterbox Turbo** | 5 秒零样本 | 快速 | 24 kHz | 英语 | 低 | 部分 — 内联标签 | CPU/CUDA | **已发布**（PR #258） |
| **HumeAI TADA 1B/3B** | 零样本 | 比 LLM-TTS 快 5 倍 | 24 kHz | EN (1B), 10 (3B) | 中等 | 部分 — 韵律 | PyTorch | **已发布**（PR #296） |
| **Kokoro-82M** | 预设语音 | CPU 实时 | 24 kHz | 8 | 极小 (82M) | 无 | 全部 | **已发布**（PR #325） |
| ~~**CosyVoice2-0.5B**~~ | 3-10 秒零样本 | 非常快 | 24 kHz | 多语言 | 低 | **是** | — | **已放弃**（PR #311）— 输出质量差 |
| ~~**VoxCPM2**~~ | 零样本 | ~0.15 RTF 流式 | 48 kHz | 30 | 中等 | 部分 — 括号风格 | **实际上仅 CUDA** | **已积压**（2026-04-18）— 参见上方说明 |
| **Fish Speech** | 10-30 秒少样本 | 实时 | 24-44 kHz | 50+ | 中等 | **是** — 词级内联 | 全部 | 候选 — 许可证待定 |
| **Fish Audio S2** | — | — | — | — | — | — | — | 候选（#385） |
| **XTTS-v2** | 6 秒零样本 | 中端 GPU | 24 kHz | 17+ | 中等 | 部分 — 从参考进行风格迁移 | 全部 | 候选 — CPML 许可证可能是障碍 |
| **Pocket TTS** (Kyutai) | 零样本 + 流式 | >1x RT 在 CPU 上 | — | 英语 + 几种欧洲语言（截至 2026 年 2 月增加了 FR/DE/PT/IT/ES） | ~100M | 无 | 优先 CPU | 候选 — MIT |
| **MOSS-TTS-Nano** | 零样本 | **在 4 个 CPU 核心上实时** | 48 kHz 立体声 | 20 | 0.1B | 部分 — MOSS-VoiceGenerator 伴侣进行文本到语音设计 | 全部（ONNX CPU 路径于 2026-04-17 移除） | **首选候选** — Apache 2.0，2026-04-13 发布，流式 |
| **VibeVoice** (Microsoft) | — | — | — | 多说话人长文本（最长 90 分钟，4 个说话人） | 1.5B | — | — | 候选（#172）— 适合故事编辑器 |
| **index-tts2** | — | — | — | — | — | — | — | 候选（#370） |
| **Voxtral TTS** (Mistral) | 零样本（短视频）+ 20 个预设语音 | 单 GPU | — | — | 4B (`Voxtral-4B-TTS-2603`) | 预设 + 克隆 | CUDA（16 GB+ VRAM） | 候选（#364）— 声称前沿质量，开放权重 |
| **Dia / Dia2** | — | — | — | — | — | — | — | 关注 — 情感优先，但根据 4 月评论有"粗糙边缘"/伪影 |
| **IndicF5** | — | — | — | 印度语言 | — | — | — | 候选（#339）— 填补印度语言空白 |
| **MiniMax Cloud TTS** | — | 云 | — | — | 不适用（API） | — | 不适用 | 社区 PR #430, #331 — 新方向（外部 API） |
| **OmniVoice** | — | — | — | — | — | — | — | 候选（#380） |
| **RVC voice conversion** | 不适用（STS） | — | — | — | — | 不适用 | 全部 | 新模态，非 TTS（#407, #347） |

**关注列表：** MioTTS-2.6B（基于 LLM 的快速 EN/JP，兼容 vLLM）、Oolel-Voices（Soynade Research，表现力模块化控制）、Faster-Qwen-TTS（#335）、Orpheus / Sesame CSM（设备端微调讨论）、Fish Audio S2 Pro / Fish Speech V1.5（基准领先但研究/非商业许可证 — 与 Fish Speech 相同的障碍）。

**深度研究检查（2026-04-18）：** MOSS-TTS-Nano 被确定为最新鲜的高对齐候选 — 通过 [OpenMOSS/MOSS-TTS](https://github.com/OpenMOSS/MOSS-TTS) README 验证（0.1B 参数，Apache 2.0，48 kHz 立体声，4 核 CPU 实时，流式，2026-04-13 发布）。专用仓库：[OpenMOSS/MOSS-TTS-Nano](https://github.com/OpenMOSS/MOSS-TTS-Nano)。Voxtral TTS 在 HF 上验证为 `mistralai/Voxtral-4B-TTS-2603`。

#### 活跃评估标准（从周期中学习）

1. **跨平台优先。** MLX 是我们 Apple Silicon 用户群的主要后端。仅 CUDA 的模型需要尚不存在的平台门控 — 发布一个会开创先例（参见 VoxCPM 说明，issues #419/#420）。
2. **首选 PyPI + Apache/MIT 许可。** 繁重的依赖项、仅 git 的安装和 `--no-deps` 变通方法维护成本高（Chatterbox 教会了我们这一点）。
3. **输出质量不可妥协。** CosyVoice 尽管有最好的指令 API，但仍被放弃。
4. **指令支持填补了真正的空白**（#173、#224、#303）。Qwen CustomVoice 通过预设说话人部分解决了这个问题；零样本克隆带指令仍然未满足。
5. **长文本 + 流式是用户要求的**（#363、#365、#464）。具有原生流式的候选（Pocket TTS、Fish Speech）获得额外权重。

### 添加新引擎（现在很简单）

借助模型配置注册表和共享的 `EngineModelSelector` 组件，添加新的 TTS 引擎需要：

1. **创建 `backend/backends/<engine>_backend.py`** — 实现 `TTSBackend` 协议（约 200-300 行）
2. **在 `backend/backends/__init__.py` 中注册** — 添加 `ModelConfig` 条目 + `TTS_ENGINES` 条目 + 工厂 elif
3. **更新 `backend/models.py`** — 将引擎名称添加到正则表达式
4. **更新前端** — 添加到引擎联合类型、`EngineModelSelector` 选项、表单模式、语言映射、配置文件类型门控（图标/标签，根据对 `kokoro` 的 grep 约 9 个文件）

`main.py` **需要零更改** — 注册表自动处理所有分派。

**平台门控尚不存在。** 如果我们添加仅 CUDA 的模型（例如 VoxCPM），我们需要在 `ModelConfig` 上添加一个新的 `requires_cuda`（或更通用的 `requires: list[device]`）标志，通过 `/models` API 连接，并在 `ModelManagement.tsx` 和 `EngineModelSelector.tsx` 中显示为锁定图标 + "需要 NVIDIA GPU" 状态。后端应在 `load_model()` 处硬错误作为安全网。

总工作量：**约 1 天**，对于文档完善且具有 PyPI 包、跨平台的模型。**约 2 天**，如果需要平台门控。参见 [`content/docs/developer/tts-engines.mdx`](content/docs/developer/tts-engines.mdx) 获取完整指南。

---

## 架构瓶颈

### ~~1. 单一后端单例~~ — 已解决

单一 TTS 后端已在 PR #254 中被线程安全的按引擎注册表取代。现在可以同时加载多个引擎。

### ~~2. `main.py` 分派点重复~~ — 已解决

以前，每个引擎都需要更新 `main.py` 中 6 个以上的硬编码分派映射（约 320 行的 if/elif 链）。`backend/backends/__init__.py` 中的模型配置注册表现在集中了所有模型元数据（`ModelConfig` 数据类），并带有辅助函数（`load_engine_model()`、`check_model_loaded()`、`engine_needs_trim()` 等）。添加新引擎需要对 `main.py` 进行零更改。

### ~~3. 模型配置分散~~ — 已解决

模型标识符、HF 仓库 ID、显示名称和引擎元数据现在合并到 `ModelConfig` 注册表中。后端感知的分支（例如 MLX vs PyTorch Qwen 仓库 ID）在注册表内部发生。前端模型选项集中在 `EngineModelSelector.tsx` 中。

### 4. 语音提示缓存假设 PyTorch 张量

`backend/utils/cache.py` 使用 `torch.save()` / `torch.load()`。LuxTTS、Chatterbox 和 Kokoro 后端通过在其语音提示字典中存储参考音频路径（或预设语音 ID）而不是张量来解决此问题。不理想但功能正常。

### 5. ~~前端假设 Qwen 模型大小~~ — 已解决

生成表单现在使用扁平模型下拉菜单，并带有基于引擎的路由。按引擎的语言过滤已到位。模型大小仅针对 Qwen / Qwen CustomVoice 发送。

### 6. 模型上无平台门控 — 新增

`ModelConfig` 无法表达硬件要求。每个引擎都显示给每个用户，无论它是否真的能加载。非 CUDA 平台上的用户在加载时发现失败（或者根本发现不了 — 有些静默回退到 CPU 并且永远不会完成）。阻止发布仅 CUDA 的引擎（VoxCPM），并且会改善今天 Intel Arc / ROCm / 仅 CPU 的 UX。参见 `ModelConfig` TODO：添加 `requires: list[Literal["cuda", "mps", "xpu", "cpu", "rocm"]]` 或等效项，通过 `/models` API 连接，在 `ModelManagement.tsx` + `EngineModelSelector.tsx` 中渲染。

### 7. 引擎膨胀 — 新增

已发布七个 TTS 引擎，更多候选在排队。Issue #419 要求区分头等和实验性。相关：issue #420 要求正式化平台支持层级。结合起来，这些将使我们能够更自信地发布更多引擎，并为用户提供更清晰的期望。

---

## 推荐优先级

### 第一层 — 立即发布

| 优先级 | PR/项目 | 影响 | 工作量 |
|----------|---------|--------|----------|
| 1 | **RTX 50 系列 / Blackwell 诊断** — 检测陈旧的 CUDA 二进制文件与 GPU 架构，提示重新下载（#417、#400、#396、#395、#390、#362） | 大量用户阻塞错误集群 | 中等 |
| 2 | **CustomVoice 下载失败**（#475、#445） | 新引擎在 MAC/Win 上被阻塞 — 回归分类 | 中等 |
| 3 | **GPU 上的 50k 字符限制**（#464） | 回归 — 分块应该处理这个 | 中等 |
| 4 | 关闭 PR #311（CosyVoice）并对 #331/#430（MiniMax）去重 | 日常维护 | 无 |
| 5 | **PR #443** — 无限离线重试循环 | 错误修复，可审查 | 低 |
| 6 | **PR #465** — 定义一级 / 二级平台 | 解除引擎膨胀决策的阻塞（#419） | 低 |
| 7 | **PR #463** — Docker 注册表自动发布 | 社区 PR，低风险 | 低 |
| 8 | **#253** — 48kHz 语音分词器 | Qwen 的质量改进 | 中等 |
| 9 | **Kokoro 配置文件 UX**（#360）— 部分通过自动切换解决 | 打磨 | 低 |

### 第二层 — 功能工作

| 优先级 | 项目 | 影响 | 工作量 |
|----------|------|--------|--------|
| 1 | **引擎层级系统**（#419）— 头等 vs 实验性，`ModelConfig` 中的平台门控 | 解除仅 CUDA 引擎（VoxCPM 等）的阻塞并打磨前端 | 中等 |
| 2 | **前端技术债务清理**（#421）+ 代码分割（#422） | 在门控 CI 使用 Biome 之前 | 中等 |
| 3 | **#154** — 有声书标签 | 长文本用户。分块 + 队列已发布。 | 中等 |
| 4 | **UI i18n**（#411 PR 提议、#392、#261） | 中文 UI + 通用本地化 | 中等 |
| 5 | **#225** — 自定义 HuggingFace 模型 | 用户提供的模型。需要重做。 | 高 |
| 6 | OpenAI 兼容 API（计划文档存在）— 另见 #448（非 Qwen 的 API） | API 稳定后工作量低 | 低 |
| 7 | LoRA 微调（PR #195） | 复杂，需要为多引擎重做 | 非常高 |
| 8 | 非 MLX 引擎的流式 | 目前仅 MLX | 中等 |
| 9 | 语音到语音 / RVC（#407、#347） | 新模态 — 不同的架构形态 | 高 |

### 第三层 — 未来引擎（首选跨平台）

| 优先级 | 项目 | 备注 |
|----------|------|-------|
| 1 | **MOSS-TTS-Nano** | 0.1B，Apache 2.0，4 核 CPU 实时，48 kHz 立体声，流式，20 种语言，2026-04-13 发布。与我们标准的最佳对齐。在承诺之前验证安装可用性。 |
| 2 | **Pocket TTS** (Kyutai) | 优先 CPU 的 100M 模型。MIT。填补流式空白，无需 CUDA 依赖。截至 2026 年 2 月增加了几种欧洲语言。 |
| 3 | **IndicF5** | 填补印度语言空白（#339）。关闭许多语言请求问题。 |
| 4 | **VibeVoice** (Microsoft, #172) | 1.5B，长文本多说话人（最长 90 分钟，4 个说话人）。非常适合故事编辑器。 |
| 5 | **Voxtral TTS** (Mistral, #364) | 4B 预设+克隆。声称前沿质量，但需要 16 GB+ VRAM — 需要先完成平台层级工作。 |
| 6 | **Fish Speech / Fish Audio S2** | 50+ 种语言，词级指令。**首先澄清许可证。**（#385） |
| 7 | **XTTS-v2** | 17+ 种语言，成熟的 pip。CPML 可能扼杀商业用途 — 验证。 |
| 8 | **index-tts2**（#370） | 未经审查。 |
| — | ~~**VoxCPM2**~~ | **已积压** — 上游仅 CUDA。当层级系统发布或 MPS 错误在上游修复时重新审视。 |

### ~~先前优先 — 现已完成~~

- ~~Kokoro 82M — 完成集成~~ **已发布**（PR #325）
- ~~Qwen CustomVoice~~ **已发布**（PR #328）
- ~~Intel Arc (XPU) 支持~~ **已发布**（PR #320）
- ~~Blackwell CUDA~~ **已发布**（PR #401，后续工作开放）
- ~~生成取消~~ **已发布**（PR #444）
- ~~macOS Intel x86_64~~ **已发布**（PR #416）

---

## 分支清单

| 分支 | PR | 状态 | 备注 |
|--------|-----|--------|-------|
| `voicebox-new-models` | — | **活跃** | 新模型研究（Fish Speech、Pocket TTS、VibeVoice 等）；VoxCPM 已评估并积压 |
| `fix/kokoro-pyinstaller-source-files` | — | 活跃 | Kokoro 冻结构建源码打包（`voicebox-new-models` 的父分支） |
| `feat/cosyvoice-engine` | #311 | 打开 — 关闭中 | CosyVoice2/3 — 已放弃，质量差 |
| `feat/kokoro` | #325 | **已合并** | Kokoro 82M + 语音配置文件类型系统 |
| `feat/qwen-custom-voice` | #328 | **已合并** | Qwen CustomVoice 预设引擎 |
| `feat/chatterbox-turbo` | #258 | **已合并** | Chatterbox Turbo + 按引擎语言 |
| `feat/chatterbox` | #257 | **已合并** | Chatterbox Multilingual |
| `feat/luxtts` | #254 | **已合并** | LuxTTS + 多引擎架构 |

---

## 快速参考：API 端点

<details>
<summary>所有当前端点</summary>

| 端点 | 方法 | 用途 |
|----------|--------|---------|
| `/health` | GET | 健康检查，模型/GPU 状态 |
| `/profiles` | POST, GET | 创建/列出语音配置文件 |
| `/profiles/{id}` | GET, PUT, DELETE | 配置文件 CRUD |
| `/profiles/{id}/samples` | POST, GET | 添加/列出语音样本 |
| `/profiles/{id}/avatar` | POST, GET, DELETE | 头像管理 |
| `/profiles/{id}/export` | GET | 将配置文件导出为 ZIP |
| `/profiles/import` | POST | 从 ZIP 导入配置文件 |
| `/generate` | POST | 生成语音（engine 参数选择 TTS 后端） |
| `/generate/stream` | POST | 流式语音（仅 MLX） |
| `/history` | GET | 列出生成历史记录 |
| `/history/{id}` | GET, DELETE | 获取/删除生成记录 |
| `/history/{id}/export` | GET | 导出生成记录 ZIP |
| `/history/{id}/export-audio` | GET | 仅导出音频 |
| `/transcribe` | POST | 转录音频（Whisper） |
| `/models/status` | GET | 所有模型状态（Qwen、LuxTTS、Chatterbox、Chatterbox Turbo、TADA、Whisper） |
| `/models/download` | POST | 触发模型下载 |
| `/models/download/cancel` | POST | 取消/关闭下载 |
| `/models/{name}` | DELETE | 删除已下载的模型 |
| `/models/load` | POST | 将模型加载到内存中 |
| `/models/unload` | POST | 卸载模型 |
| `/models/progress/{name}` | GET | SSE 下载进度 |
| `/tasks/active` | GET | 活跃的下载/生成（带内联进度） |
| `/stories` | POST, GET | 创建/列出故事 |
| `/stories/{id}` | GET, PUT, DELETE | 故事 CRUD |
| `/stories/{id}/items` | POST, GET | 故事项目 CRUD |
| `/stories/{id}/export` | GET | 导出故事音频 |
| `/channels` | POST, GET | 音频通道 CRUD |
| `/channels/{id}` | PUT, DELETE | 通道更新/删除 |
| `/cache/clear` | POST | 清除语音提示缓存 |
| `/server/cuda/status` | GET | CUDA 二进制文件可用性 |
| `/server/cuda/download` | POST | 下载 CUDA 二进制文件 |
| `/server/cuda/switch` | POST | 切换到 CUDA 后端 |

</details>