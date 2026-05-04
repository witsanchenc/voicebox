# 端到端模型生成测试 — 设计文档

## 目标

一个可在 macOS 和 Windows 上运行的单一脚本，针对**冻结的 PyInstaller 二进制文件**（而非开发服务器）执行所有 TTS 模型，捕获每个模型的通过/失败状态及错误信息，并在任一模型失败时以非零状态码退出。生成过程严格按顺序执行——每次仅加载一个模型。

## 测试矩阵（10 次运行）

源自 `backend/backends/__init__.py:185-316`。每行对应一次 `POST /generate` 调用。

| # | 引擎（engine）        | 模型大小（model_size） | 配置文件类型（profile kind） | 备注 |
|---|-----------------------|------------|--------------|-------|
| 1 | `qwen`                | `1.7B`     | 克隆（cloned）       | 需要参考音频 |
| 2 | `qwen`                | `0.6B`     | 克隆（cloned）       | |
| 3 | `qwen_custom_voice`   | `1.7B`     | 预设（preset）       | `preset_voice_id="Ryan"` |
| 4 | `qwen_custom_voice`   | `0.6B`     | 预设（preset）       | `preset_voice_id="Ryan"` |
| 5 | `luxtts`              | —          | 克隆（cloned）       | 仅英文 |
| 6 | `chatterbox`          | —          | 克隆（cloned）       | |
| 7 | `chatterbox_turbo`    | —          | 克隆（cloned）       | 仅英文 |
| 8 | `tada`                | `1B`       | 克隆（cloned）       | tada-1b，仅英文 |
| 9 | `tada`                | `3B`       | 克隆（cloned）       | tada-3b-ml，多语言 |
| 10| `kokoro`              | —          | 预设（preset）       | `preset_voice_id="af_heart"` |

克隆引擎（1、2、5、6、7、8、9）共享**一个**配置文件，该配置文件使用参考 WAV 文件创建一次。预设配置文件分别创建，一个用于 kokoro，一个用于 qwen_custom_voice。

每次运行的语言：`en`（覆盖所有引擎支持的语言集）。

## 端到端流程

```
1. 解析路径          → 查找二进制文件，若缺失则构建
2. 启动二进制文件    → 使用 --port --data-dir --parent-pid 参数生成进程
3. 等待 /health      → 轮询直到 status=="healthy" 或 120 秒超时
4. 创建配置文件      → 1 个克隆 + 2 个预设，通过 /profiles（+ /samples）
5. 对于矩阵中的每个（引擎，模型大小）：
     a. 检查缓存       → GET /models/status → 已缓存？短超时：长超时
     b. POST /generate    → 获取 generation_id
     c. 流式获取 /status    → 消费 SSE 直到完成/失败/超时
     d. 记录结果     → {engine, model_size, status, duration, error, elapsed}
6. 写入结果          → JSON + Markdown 表格到 ./results/
7. 关闭二进制文件    → SIGTERM，回退到 kill，验证端口已释放
8. 退出代码          → 全部通过为 0，否则为 1
```

## 二进制文件解析

搜索顺序——**优先命中**：

| 平台 | 路径 | 构建类型 |
|----------|------|------------|
| macOS    | `backend/dist/voicebox-server-cuda/voicebox-server-cuda` | onedir（CUDA，Mac 上很少见） |
| macOS    | `backend/dist/voicebox-server`                          | onefile（CPU） |
| Windows  | `backend\dist\voicebox-server-cuda\voicebox-server-cuda.exe` | onedir（CUDA） |
| Windows  | `backend\dist\voicebox-server.exe`                      | onefile（CPU） |

如果都不存在，运行 `python backend/build_binary.py` 并等待其完成（可能需要 5-20 分钟）。如果构建本身失败，则给出明确的错误信息。`--skip-build` 标志强制"未找到二进制文件时报错退出"而非自动构建。

## 启动命令

镜像 Tauri 在 `tauri/src-tauri/src/main.rs:369-388` 中的启动方式：

```
<binary> --host 127.0.0.1 --port <free-port> --data-dir <tempdir> --parent-pid <test-pid>
```

- **端口（Port）**：先在 Python 中绑定到 `0` 以获取空闲端口，然后传递该端口号。
- **数据目录（Data dir）**：`tempfile.mkdtemp(prefix="voicebox-e2e-")`。运行后删除，除非指定 `--keep-data-dir`。配置文件和生成的 WAV 文件存放在此处。
- **父进程 PID（Parent PID）**：当前 Python PID——确保测试崩溃时后端进程也随之终止（`server.py:102-224` 中的看门狗机制）。
- **标准输出/标准错误（stdout/stderr）**：同时输出到 `./results/server-<timestamp>.log` 日志文件和循环内存缓冲区。模型失败时，缓冲区的最后 100 行会附加到该模型的错误记录中。

## 配置文件设置

一个克隆配置文件，所有克隆引擎共享：

```http
POST /profiles
{
  "name": "e2e-cloned",
  "voice_type": "cloned",
  "language": "en"
}
```

然后：

```http
POST /profiles/{id}/samples   (multipart)
  file: <reference WAV>
  reference_text: <exact transcription>
```

两个预设配置文件：

```http
POST /profiles
{ "name": "e2e-kokoro",  "voice_type": "preset", "language": "en",
  "preset_engine": "kokoro",            "preset_voice_id": "af_heart" }

POST /profiles
{ "name": "e2e-qwen-cv", "voice_type": "preset", "language": "en",
  "preset_engine": "qwen_custom_voice", "preset_voice_id": "Ryan" }
```

## 生成请求（每个矩阵行）

```http
POST /generate
{
  "profile_id": "<appropriate profile>",
  "text": "The quick brown fox jumps over the lazy dog.",
  "language": "en",
  "engine": "<engine>",
  "model_size": "<size or omitted>",
  "seed": 42,
  "normalize": true
}
```

响应中的 `id` 用于 SSE 状态循环（`GET /generate/{id}/status`，`routes/generations.py:190-227`）。循环读取行，直到收到包含 `status in ("completed", "failed")` 的负载，然后跳出循环。

## 超时策略（区分处理）

在生成**之前**检查 `GET /models/status` 以获取目标模型：

| 已缓存？ | 每个模型超时时间 | 理由 |
|---------|-------------------|-----------|
| 是     | **3 分钟**     | 仅推理；对 CPU 构建已足够宽松 |
| 否      | **20 分钟**    | 首次运行 Hugging Face 下载可达 8 GB（tada-3b-ml） |

超时时：取消 SSE 流，将该行标记为 `timeout`，然后继续下一行。不要因一次超时而中止整个运行。

## 结果格式

`./results/e2e-<platform>-<arch>-<timestamp>.json`：

```json
{
  "platform": "darwin-arm64",
  "binary": "/abs/path/voicebox-server",
  "binary_size_mb": 612,
  "started_at": "2026-04-16T12:34:56Z",
  "finished_at": "...",
  "results": [
    {
      "engine": "qwen",
      "model_size": "1.7B",
      "status": "passed|failed|timeout",
      "generation_id": "...",
      "was_cached": true,
      "elapsed_seconds": 12.4,
      "audio_duration": 3.1,
      "audio_path": "/tmp/.../gen.wav",
      "error": null,
      "server_log_tail": null
    }
  ]
}
```

配套文件 `./results/e2e-<...>.md`：

```
# Voicebox E2E — darwin-arm64 — 2026-04-16 12:34

| 引擎（Engine）     | 大小（Size） | 状态（Status） | 耗时（Elapsed） | 错误（Error） |
|---------------------|------|--------|---------|-------|
| qwen                | 1.7B | 通过（PASS）   |  12.4s  |       |
| qwen                | 0.6B | 失败（FAIL）   |   4.1s  | CUDA 内存不足（OOM）：... |
...
```

## 命令行标志

```
python -m backend.tests.test_all_models_e2e [flags]

--binary PATH           使用此二进制文件而非自动检测
--skip-build            未找到二进制文件时报错退出（不自动构建）
--reference-wav PATH    参考音频（默认：backend/tests/fixtures/reference_voice.wav）
--reference-text STR    转录文本（默认：从 fixtures/reference_voice.txt 读取）
--only ENGINE[,...]     仅运行这些引擎（例如 kokoro,qwen）
--skip ENGINE[,...]     跳过这些引擎
--keep-data-dir         运行后不删除临时目录
--timeout-cached SEC    覆盖 180 秒
--timeout-download SEC  覆盖 1200 秒
--port N                覆盖自动选择的端口
--output-dir PATH       默认：backend/tests/results/
```

## 文件布局

```
backend/tests/
├── E2E_MODEL_TEST_DESIGN.md       （本文档）
├── test_all_models_e2e.py         （主脚本，约 400-500 行代码）
├── fixtures/
│   ├── reference_voice.wav        （用户提供，约 5-15 秒清晰语音）
│   └── reference_voice.txt        （精确转录文本）
└── results/                       （被 git 忽略）
    ├── e2e-darwin-arm64-<ts>.json
    ├── e2e-darwin-arm64-<ts>.md
    └── server-<ts>.log
```

该脚本仅使用标准库 + `httpx`（或 `requests`）+ `sseclient-py`——这些都已包含在 `backend/requirements.txt` 中。不使用 pytest，以便在全新检出时作为单个命令调用。

## 安全与清理

- 始终在 `try/finally` 中终止生成的二进制进程。在 Windows 上，使用 `taskkill /F /T` 终止整个进程树（Tauri 也采用相同方式）。
- 关闭时验证端口已释放（Tauri 在 `main.rs:114-186` 中的端口重用检查可能会捕获到幽灵进程）。
- 默认不触碰用户的 Hugging Face 缓存——让服务器使用 `HF_HUB_CACHE` / `VOICEBOX_MODELS_DIR`。传递 `--isolated-cache` 会将两个环境变量指向临时目录，以实现真正的冷启动运行（仅限选择加入；每次都会重新下载）。

## 非目标

- 不验证音频质量（无词错误率（WER），无波形比较）。通过 = "端点返回 `completed` 并生成了非空的 WAV 文件"。
- 不测试语音转文本（STT）（Whisper）、效果链、频道或流式端点。
- 当前不在 CI 上运行——在开发机器上由人工调用。CI 集成将在脚本稳定后作为后续工作。
- 运行之间不卸载模型——模型保持加载状态；服务器自行管理缓存淘汰。
- 不检查二进制文件的版本漂移。
- 不在 qwen_custom_voice 运行中测试 `instruct` 参数。