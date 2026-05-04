# MCP 服务器 — Voicebox 快速实现

**状态：** v1 已发布 — HTTP 传输、全部 4 个工具、每个客户端绑定、`POST /speak`、stdio 垫片（二进制已构建，打包到 Tauri 侧车中）、设置 UI、通过 SSE 和 Rust 端 `dictate:show` 处理器的语音药丸，以便代理发起的语音在屏幕上显示药丸。`cargo check` 干净，`tsc` 干净，完整的 Inspector 往返验证通过。
**最后审查：** 2026-04-23

## 状态

### 已发布（后端）
- **`fastmcp` + `sse-starlette`** 已固定在 `backend/requirements.txt` 中。
- **`backend/mcp_server/`** 包，包含 `server.py`、`tools.py`、`context.py`、`resolve.py`、`events.py`、`README.md`。命名为 `mcp_server`（而非 `mcp`）以避免与 FastMCP 内部导入的已安装 `mcp` PyPI 包发生名称遮蔽冲突。
- **在 `/mcp` 挂载可流式 HTTP**，通过 FastMCP 的 `http_app(transport='http')` 实现。子应用的生命周期通过 `backend/app.py` 中的 `@asynccontextmanager lifespan=` 与 Voicebox 自身的启动/关闭组合在一起（已从已弃用的 `@app.on_event` 处理器迁移）。
- **四个 MCP 工具**，使用点号命名以匹配登录页面和生态系统约定：
  - `voicebox.speak(text, profile?, engine?, personality?, language?)`
  - `voicebox.transcribe(audio_base64?, audio_path?, language?, model?)`
  - `voicebox.list_captures(limit, offset)`
  - `voicebox.list_profiles()`
- **`ClientIdMiddleware`** 在每个 `/mcp*` 请求上将 `X-Voicebox-Client-Id` 提取到 `ContextVar` 中；自动标记 `MCPClientBinding.last_seen_at`，如果客户端是新的则自动创建行。
- **配置文件解析优先级** `显式 → 每个客户端绑定 → capture_settings.default_playback_voice_id → 错误`。`services/profiles.get_profile_orm_by_name_or_id()` 允许代理通过名称（"Morgan"）而非 UUID 传递语音。
- **`MCPClientBinding` 表**（新增）通过 `Base.metadata.create_all` 实现 — 无需迁移。
- **绑定 REST：** `GET|PUT /mcp/bindings`、`DELETE /mcp/bindings/{client_id}`。
- **`POST /speak`** 用于非 MCP 调用者（shell / ACP / A2A）的 REST 封装。相同的 `resolve_profile` 优先级，与 MCP 工具相同的代码路径。
- **位于 `backend/mcp_shim/__main__.py` 的 Stdio 垫片** — 约 200 行的 `httpx` 代理；读取环境变量（`VOICEBOX_PORT`、`VOICEBOX_HOST`、`VOICEBOX_CLIENT_ID`），等待 `/health`，然后流式传输 JSON-RPC ↔ SSE。在 `mcp` SDK 的会话管理助手握手失败后自行编写。冒烟测试：`initialize`、`tools/list` 和 `tools/call` 均能干净地往返。
- **药丸 SSE：** `GET /events/speak`（`sse-starlette`）从 MCP 工具和 `POST /speak` 发出 `speak-start`，从 `services/generation.run_generation` 的 finally 块发出 `speak-end`。
- **PyInstaller：**
  - `backend/build_binary.py` `--shim` 标志构建一个最小的 `voicebox-mcp` 二进制文件（明确排除 torch/transformers/mlx 等，目标 <20 MB）。
  - 主服务器规范通过 `--collect-all` / `--hidden-import` 获取 `fastmcp`、`mcp`、`sse_starlette` 和 `backend.mcp_server.*`。
- **`backend/mcp_server/README.md`** 快速入门（Inspector、`.mcp.json` 代码片段、工具参考）。

### 已发布（前端）
- **`设置 → MCP`** 页面（`app/src/components/ServerTab/MCPPage.tsx`）：
  - 三个复制粘贴代码片段，自动填充检测到的 `serverUrl`：HTTP（推荐）、Claude Code CLI 单行命令、stdio 回退。
  - 默认语音选择器（绑定到 `capture_settings.default_playback_voice_id`，与 Captures 标签页的"播放为语音"共享）。
  - 每个客户端绑定表，带有内联配置文件选择器、移除按钮和每 10 秒刷新一次的连接状态指示器。
  - 添加绑定表单，包含 client_id / label / profile 下拉菜单。
- **`useMCPBindings`** TanStack 钩子（乐观删除，在 upsert 时失效）。
- **`useSpeakEvents`** 钩子 — 自动重新连接的 `EventSource('/events/speak')`，跟踪活动的 generation_id，暴露一个滴答作响的已用毫秒计时器，以便药丸的时钟前进。
- **`CapturePill`** 具有新的 `'speaking'` 状态 + "Speaking" 标签 + 播放条模式。
- **`DictateWindow`** 订阅语音事件，并在代理说话时覆盖 `pillState`。在语音开始时发出 `dictate:show`，以便 Rust 端可以显示药丸窗口。
- 路由 + `ServerTab` 标签栏已连接到 `/settings/mcp`。

### 已发布（原生 shell）
- **`tauri.conf.json`** — `voicebox-mcp` 已添加到 `externalBin`（与 `voicebox-server` 一起）。
- **`dictate:show` 监听器** 在 `tauri/src-tauri/src/main.rs` 中 — 调用一个新的 `show_dictate_window(app_handle)` 助手，该助手镜像热键监视器的位置+显示逻辑（取消点击穿透，重新定位到当前监视器的顶部中央，显示）。代理发起的语音现在使药丸在屏幕上可见。

### 已验证端到端（本次会话，通过 curl）
- `/mcp/` init → `tools/list` → `tools/call voicebox.speak` → 实际音频播放（Jarvis，1.68 秒）。
- `POST /speak` 使用 `X-Voicebox-Client-Id: claude-code` 解析到绑定的 Jarvis 配置文件，无需传递 `profile`。
- `/events/speak` 按顺序发出 `ready`、`speak-start`、`speak-end`，generation_id 贯穿两者。
- Stdio 垫片：`echo {…} | python -m backend.mcp_shim` 为所有 4 个方法返回有效的 JSON-RPC。
- `last_seen_at` 在首次调用时自动标记；绑定行自动创建。
- 前端 `tsc --noEmit`：干净。
- 在 Tauri crate 上 `cargo check`：干净。

### 待完成（发布前必须完成）
- **在 Windows/Linux 上构建垫片的 CI** — `python backend/build_binary.py --shim` 已连接并为 `aarch64-apple-darwin` 干净构建（18 MB，安装在 `tauri/src-tauri/binaries/voicebox-mcp-aarch64-apple-darwin`，Tauri `cargo check` 通过）。Windows 和 Linux 三元组（`x86_64-pc-windows-msvc`、`x86_64-unknown-linux-gnu`）需要在各自的 CI 运行器中进行相同的构建，并将工件与 macOS 二进制文件一起放置。
- **stdio 代码片段中的 Windows/Linux 路径** — 设置页面硬编码了 macOS 路径（`/Applications/Voicebox.app/Contents/MacOS/voicebox-mcp`）。需要每个操作系统的切换（`%LOCALAPPDATA%\Programs\Voicebox\voicebox-mcp.exe`、Linux 捆绑路径），理想情况下 Tauri shell 在运行时解析其自己的应用程序路径并将其注入到代码片段中。

### 锦上添花（后续迭代）
- **一键安装按钮** — 通过 Tauri 命令写入/合并到 `~/.claude/settings.json`、`~/.cursor/mcp.json` 等。目前复制粘贴即可工作；这纯粹是人体工程学改进。
- **用于 Claude Desktop 的 `.mcpb` 桌面扩展**（单个文件，双击安装）。仅限 Claude Desktop，因此优先级低于代理工具人群。
- **重构 hotkey_monitor.rs 显示逻辑** 以调用 `show_dictate_window()` 而不是复制位置+显示块。在发布时跳过以避免回归经过良好测试的和弦路径。
- **`Generation.source` 上的来源归属** — 目前为 `"manual" | "personality_speak"`；添加 `"mcp"` / `"rest"` 将允许 Captures 标签页按 MCP 发起的行进行过滤。

## 背景

Voicebox 已经提供了 I/O 界面（Captures、Generate、人格驱动的 `/profiles/{id}/speak`），但本地 AI 代理无法访问其中任何一个。此计划添加了一个模型上下文协议服务器，以便 Claude Code / Cursor / Cline 可以调用 `voicebox.speak`、`voicebox.transcribe`、`voicebox.list_captures` 和 `voicebox.list_profiles` — 将 Voicebox 转变为用户机器上每个代理的本地语音层（`docs/plans/VOICE_IO.md` 的第 5 阶段）。

实现"Claude Code 用克隆语音说话"的最短路径：在现有的 FastAPI/uvicorn 进程中于 `/mcp` 挂载 **FastMCP**（可流式 HTTP），用户将其安装为 URL（`{"url": "http://127.0.0.1:17493/mcp"}`）— 这是长期运行本地服务的生态系统惯用形态。通过新的 `mcp_client_bindings` 表 + 设置 UI 实现每个客户端语音绑定，从 `X-Voicebox-Client-Id` 标头解析。一个 **stdio 垫片二进制文件** `voicebox-mcp` 作为回退侧车捆绑，用于无法使用 HTTP MCP 的客户端。一个公共的 `POST /speak` REST 封装覆盖非 MCP 调用者（shell 脚本、ACP、A2A）。一个 `speaking` 药丸状态为代理发起的音频提供可见性 — 对信任至关重要，不可协商。

## 架构

```
Claude Code / Cursor / Windsurf / VS Code MCP
        │
        ├─ HTTP（主要）────────────────────┐
        │   {"url": ".../mcp"}                │
        │                                      │
        └─ stdio（回退）───────────────▶ [voicebox-mcp 垫片二进制文件]
           {"command": "/abs/path/voicebox-mcp"}      （绝对路径；
                                               │      设置页面
                                               │      为您复制）
                                               ▼
                                         uvicorn + FastAPI（端口 17493）
                                           ├─ /mcp    （FastMCP，可流式 HTTP）
                                           └─ /speak  （用于非 MCP 调用者的 REST 封装）
                                                 └─ 工具调用现有服务
```

- **传输：** 可流式 HTTP 作为主要方式（2025 年 11 月规范，后 SSE）。Claude Code、Cursor、Windsurf 和 VS Code MCP 扩展都支持 HTTP — 这是长期运行本地服务的惯用形态，而 Voicebox 已经是这样。
- **Stdio 回退：** `voicebox-mcp` 二进制文件捆绑在应用程序内部，用于无法使用 HTTP MCP 的客户端。设置页面使用检测到的绝对路径呈现确切的代码片段 — 用户复制、粘贴、完成。无需 PATH 操作，无需自定义 CLI 封装。
- **身份：** HTTP 客户端在其 MCP 配置的 `headers` 块中设置 `X-Voicebox-Client-Id` 标头。Stdio 客户端设置 `VOICEBOX_CLIENT_ID` 环境变量，垫片将其作为相同的 HTTP 标头转发。服务器将其读入 `ContextVar`。
- **配置文件解析优先级：** 显式工具参数 → 每个客户端 `MCPClientBinding.profile_id` → `capture_settings.default_playback_voice_id` → 错误。
- **端口：** `17493`，与 `tauri/src-tauri/src/main.rs:63`（`SERVER_PORT` 常量）匹配。垫片默认值，可通过 `VOICEBOX_PORT` 环境变量覆盖。
- **非 MCP 访问：** `POST /speak` 是围绕相同工具路径的轻量级 REST 封装 — 一个用于 shell 脚本、ACP、A2A 以及任何非 MCP 原生内容的端点。

## 库选择

- **`fastmcp`**（PyPI — 安装时验证规范导入是独立的 `fastmcp` 还是来自合并后的 `mcp` 包的 `mcp.server.fastmcp`；API 相同）。
- **`sse-starlette`** 用于 `/events/speak` 药丸状态广播。
- **`httpx` + `anyio`** 已存在 — 由垫片使用。

## 数据模型

新表，**每个 client_id 一行**（不是单例 — 可扩展到未知客户端，与设置 UI 列表 1:1 映射）：

```python
# backend/database/models.py
class MCPClientBinding(Base):
    __tablename__ = "mcp_client_bindings"
    client_id       = Column(String, primary_key=True)        # "claude-code", "cursor", ...
    label           = Column(String, nullable=True)
    profile_id      = Column(String, ForeignKey("profiles.id"), nullable=True)
    default_engine  = Column(String, nullable=True)
    default_personality = Column(Boolean, nullable=False, default=False)  # 说话前重写的默认值
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

全局默认值保留在 `capture_settings.default_playback_voice_id` 中 — 无重复。迁移：`backend/database/migrations.py` 中的新 `_migrate_mcp_client_bindings()` 使用 `CREATE TABLE IF NOT EXISTS`，镜像现有的幂等添加列模式。

## 文件计划

### 后端 — 新增

| 文件 | 用途 |
|---|---|
| `backend/mcp/__init__.py` | 包标记 |
| `backend/mcp/server.py` | `build_mcp_server()` + `mount_into(app)`；注册工具、中间件、在 `/mcp` 挂载 |
| `backend/mcp/tools.py` | 4 个 `@mcp.tool()` 函数 — 现有服务的轻量级封装 |
| `backend/mcp/context.py` | `current_client_id: ContextVar[str \| None]` + Starlette 中间件 |
| `backend/mcp/resolve.py` | `resolve_profile(explicit, client_id, db) -> VoiceProfile \| None` |
| `backend/mcp/events.py` | 内存中的 `asyncio.Queue` 发布/订阅，用于语音开始/语音结束 |
| `backend/mcp/README.md` | MCP Inspector 快速入门 + `.mcp.json` 代码片段 |
| `backend/mcp_shim/__init__.py`、`__main__.py` | Stdio ↔ 可流式 HTTP 代理（约 150 行） |
| `backend/voicebox-mcp.spec` | 垫片的 PyInstaller 规范（从 `hiddenimports` 中剥离 torch/transformers） |
| `backend/routes/speak.py` | `POST /speak {text, profile?, engine?, personality?, language?}` — 用于非 MCP 代理的 `resolve_profile()` + `generate_speech()` 的 REST 封装 |

### 后端 — 修改

| 文件 | 更改 |
|---|---|
| `backend/app.py` | 将 `@app.on_event("startup"/"shutdown")`（第 185、268 行）迁移到 `FastAPI()` 上的 `lifespan=` 关键字参数，使用 `AsyncExitStack`；在 `register_routers` 之后调用 `mount_into(application)`。注册 `ClientIdMiddleware`。 |
| `backend/routes/profiles.py` | 在 `speak_in_character`（第 453 行）中：进入时 `events.publish("speak-start", {...})`；完成钩子发布 `speak-end`。接受可选的 `source="mcp"` 标记。 |
| `backend/services/generation.py` | `run_generation` 完成路径发布 `speak-end`。 |
| `backend/services/profiles.py` | 新的 `async def get_profile_by_name_or_id(name_or_id, db)` — 先按 ID 查找，不区分大小写的名称回退。 |
| `backend/database/models.py` | 添加 `MCPClientBinding`。 |
| `backend/database/migrations.py` | 添加 `_migrate_mcp_client_bindings`。 |
| `backend/models.py` | 添加 `MCPClientBindingResponse`、`MCPClientBindingUpdate`。 |
| `backend/routes/__init__.py` | 注册 `mcp_bindings_router`、`speak_router`、`events_router`。 |
| `backend/routes/mcp_bindings.py`（新增） | 绑定的 REST CRUD（列表、upsert、删除）。 |
| `backend/routes/events.py`（新增） | `GET /events/speak` — 订阅事件队列的 `EventSourceResponse`。 |
| `backend/requirements.txt` | `+ fastmcp`（或 `mcp>=1.0`）、`+ sse-starlette` |
| `backend/voicebox-server.spec` | `hiddenimports += ['mcp', 'mcp.server', 'fastmcp']` |
| `backend/build_binary.py` | 为 `voicebox-mcp.spec` 第二次调用 PyInstaller；复制到 `tauri/src-tauri/binaries/` 并附带目标三元组后缀 |

### 前端 — 新增

| 文件 | 用途 |
|---|---|
| `app/src/components/ServerSettings/MCPBindings.tsx` | 设置部分 — 默认语音 + 每个客户端绑定行 + `.mcp.json` 复制粘贴速查表 |
| `app/src/lib/hooks/useMCPBindings.ts` | TanStack Query 镜像 `useCaptureSettings` |
| `app/src/lib/api/mcp.ts` | `listMCPBindings` / `upsertMCPBinding` / `deleteMCPBinding` |

### 前端 — 修改

| 文件 | 更改 |
|---|---|
| `app/src/components/DictateWindow/DictateWindow.tsx` | 打开 `EventSource('/events/speak')`；在 `speak-start` 时将药丸设置为 `speaking` 并显示配置文件名称；在 `speak-end` 时关闭。 |
| `app/src/components/CapturePill/CapturePill.tsx` | 添加 `speaking` 分支 — 重用活动波形，将状态标签替换为配置文件名称。 |
| `app/src/lib/hooks/useCaptureRecordingSession.ts` | 将 `speaking` 注入联合到派生的药丸状态中。 |
| `app/src/lib/api/types.ts` | `MCPClientBinding`、`MCPClientBindingUpdate` 类型。 |
| `app/src/components/ServerSettings/index.tsx` | 在标签聚合器中注册新的 MCP 部分。 |

### Tauri

| 文件 | 更改 |
|---|---|
| `tauri/src-tauri/tauri.conf.json` | `"externalBin": ["binaries/voicebox-server", "binaries/voicebox-mcp"]` |
| `tauri/src-tauri/binaries/voicebox-mcp-<triple>` | 来自 PyInstaller 的构建工件 |

## 工具签名

所有工具都读取 `current_client_id.get()`（来自中间件）。返回 JSON 可序列化的字典。

工具使用**点号名称**注册（`voicebox.speak` 等），以匹配登录页面和行业约定（`filesystem.read_file`、`github.create_issue`）。Python 函数名称保持蛇形命名法；点号放在 `name=` 关键字参数中。

```python
# backend/mcp/tools.py

@mcp.tool(name="voicebox.speak")
async def speak(text: str,
                profile: str | None = None,     # 名称或 ID
                engine: str | None = None,
                personality: bool | None = None,  # true → 在 TTS 之前通过配置文件的个性 LLM 重写
                language: str | None = None) -> dict:
    """在语音配置文件中说话。返回 {generation_id, status, profile, poll}。"""
    # 通过优先级解析配置文件，委托给 generate_speech — 路由
    # 通过在对输入运行正常 TTS 管道之前运行 rewrite_as_profile 来尊重 `personality=True`。

@mcp.tool(name="voicebox.transcribe")
async def transcribe(audio_base64: str | None = None,
                     audio_path: str | None = None,    # 绝对本地路径
                     language: str | None = None,
                     model: str | None = None) -> dict:
    """转录音频。恰好使用 audio_base64/audio_path 之一。返回 {text, duration, language}。"""
    # 验证路径可读，大小 < 200 MB，然后调用 services.transcribe.transcribe_bytes

@mcp.tool(name="voicebox.list_captures")
async def list_captures(limit: int = 20, offset: int = 0) -> dict:
    """最近的捕获及其转录。返回 {captures: [...]}"""

@mcp.tool(name="voicebox.list_profiles")
async def list_profiles() -> dict:
    """可用的语音配置文件。返回 {profiles: [{id, name, voice_type, has_personality}]}"""
```

### `POST /speak`（非 MCP REST 封装）

```python
# backend/routes/speak.py
@router.post("/speak", response_model=GenerationResponse)
async def speak(data: SpeakRequest, request: Request, db: Session = Depends(get_db)):
    """与 MCP 工具相同的行为 — 用于 shell 脚本、ACP、A2A 或任何非 MCP 内容。"""
    client_id = request.headers.get("X-Voicebox-Client-Id")
    profile = resolve_profile(data.profile, client_id, db)
    if profile is None: raise HTTPException(400, "未解析到语音配置文件。")
    req = GenerationRequest(profile_id=profile.id, text=data.text,
                            language=data.language or "en",
                            engine=data.engine or "qwen",
                            personality=bool(data.personality))
    return await generate_speech(req, db)
```

`SpeakRequest`：`{ text: str, profile: str | None, engine: str | None, personality: bool | None, language: str | None }`。对于 `profile` 接受名称或 ID（通过 `resolve_profile`）。`personality=None` 表示"使用每个客户端绑定的 `default_personality`"；显式的 `true`/`false` 始终优先。与 MCP 工具相同的优先级，以便两个界面行为相同。

## 挂载点（`backend/app.py`）

```python
# 在 register_routers(application) 之后：
from .mcp.server import mount_into
mount_into(application)
```

`mount_into` 安装 `ClientIdMiddleware` 并调用 `app.mount("/mcp", mcp.streamable_http_app())`。

**生命周期迁移是关键** — FastMCP 的会话管理器需要 `lifespan=` 关键字参数，而不是 `@app.on_event`。使用 `contextlib.AsyncExitStack` 将现有的启动/关闭主体包装在 `@asynccontextmanager` 中，以便 Voicebox 的初始化和 FastMCP 的会话管理器都运行。在迁移后验证开发版和打包版构建。

## Stdio 垫片（`backend/mcp_shim/__main__.py`）

1. 端口：`int(os.environ.get("VOICEBOX_PORT", "17493"))`。
2. 客户端 ID：`os.environ.get("VOICEBOX_CLIENT_ID", "unknown")`。
3. 健康探测 `GET /health`，30 秒容忍度（torch 导入缓慢）。失败时，在 stdout 上发出 JSON-RPC 错误，退出码 1。
4. 连接可流式 HTTP MCP 客户端到 `http://127.0.0.1:{port}/mcp`，带有 `X-Voicebox-Client-Id: {client_id}` 标头。
5. 双向代理 JSON-RPC — stdin → HTTP，SSE → stdout。如果可用，使用 `mcp` SDK 内置的 stdio↔HTTP 桥接；否则约 40 行的 asyncio。
6. Stdout = 仅 JSON-RPC。所有日志输出到 stderr。

PyInstaller 规范仅保留 `mcp`、`httpx`、`anyio`、`click` — 目标二进制文件 <20 MB。

## 药丸 `speaking` 状态

- `backend/mcp/events.py`：模块级 `_subscribers: list[asyncio.Queue]` + `publish(kind, payload)` + `subscribe() -> Queue`。
- `speak_in_character` 在 `task_manager.start_generation` 之后立即发布 `speak-start`，包含 `{generation_id, profile_id, profile_name, source}`；`run_generation` 的完成路径发布 `speak-end`。
- `/events/speak` → `EventSourceResponse`。
- `DictateWindow` 在现有的 `dictate:*` 监听器旁边打开 `EventSource`，将 `speak-start/end` 映射到带有配置文件名称的药丸 `speaking` 模式。
- 可选过滤器：仅当 `source === "mcp"` 时显示药丸（避免手动说话流程中药丸的频繁变化）。稍后通过设置切换。

## 设置 UI（`MCPBindings.tsx`）

- **全局默认语音** 选择器绑定到 `capture_settings.default_playback_voice_id`（重用 `useCaptureSettings`）。
- **每个客户端表** — 添加/编辑/删除 `{client_id, label, profile_id, default_engine, default_personality}` 行。使用 `useMCPBindings`。
- **连接速查表** — 两个标签页，HTTP（默认）和 Stdio（回退），每个已知客户端带有复制到剪贴板的代码片段：

  HTTP 格式（主要）：
  ```json
  {"mcpServers": {"voicebox": {
    "url": "http://127.0.0.1:17493/mcp",
    "headers": {"X-Voicebox-Client-Id": "claude-code"}
  }}}
  ```

  Stdio 格式（回退，绝对路径从检测到的应用程序位置自动填充）：
  ```json
  {"mcpServers": {"voicebox": {
    "command": "/Applications/Voicebox.app/Contents/MacOS/voicebox-mcp",
    "env": {"VOICEBOX_CLIENT_ID": "claude-code"}
  }}}
  ```

  加上 Claude-Code 特定的单行命令：
  ```
  claude mcp add voicebox --transport http --url http://127.0.0.1:17493/mcp --header "X-Voicebox-Client-Id: claude-code"
  ```
- **一键安装按钮** 用于已知客户端（v1：通过 `claude mcp add` 调用的 Claude Code，以及一个用于 Cursor/Windsurf 的配置文件写入器，其配置位置已知）。每个都有一个匹配的"移除"按钮。隐藏未在磁盘上检测到的客户端的按钮。
- **连接状态** — 每个绑定旁边的小指示器，显示该 `client_id` 上次实际调用服务器的时间（由中间件记录的滚动时间戳），以便用户知道他们的安装是否有效。

## 有序任务列表（最短路径优先）

1. `fastmcp` + `sse-starlette` → `backend/requirements.txt`；安装。
2. 添加 `backend/mcp/{server,tools,context,resolve}.py`，注册 4 个工具为 `voicebox.speak` 等（尚无中间件 — 仅全局默认配置文件）。
3. 将 `app.py` 迁移到 `lifespan=`；在 `/mcp` 挂载 FastMCP。
4. **里程碑：** `npx @modelcontextprotocol/inspector http://127.0.0.1:17493/mcp` — 调用 `voicebox.speak`，听到音频。
5. 添加 `get_profile_by_name_or_id`；连接工具的 `profile` 参数。
6. `MCPClientBinding` 模型 + 迁移；中间件；完整的 `resolve_profile` 优先级。
7. `backend/routes/speak.py` — `POST /speak` REST 封装，重用 `resolve_profile` + `speak_in_character`。
8. `/mcp/bindings` REST + `MCPBindings.tsx` UI，带有 HTTP 和 stdio 复制代码片段、检测到的客户端的一键安装以及连接状态指示器。**用户在此步骤后可以将 Voicebox 安装为 MCP 服务器。**
9. `backend/mcp_shim/__main__.py` + PyInstaller 规范 + `build_binary.py` 第二次传递；将 `voicebox-mcp` 注册为 Tauri 侧车。（回退路径上线。）
10. 事件队列 + `/events/speak` SSE + `DictateWindow` `speaking` 药丸状态。
11. `backend/mcp/README.md` 快速入门。

Claude Code 可以在步骤 4 之后调用 `voicebox.speak`（直接 HTTP，手动配置）。步骤 8 使其成为一键体验。步骤 9 为无法使用 HTTP MCP 的客户端添加了 stdio 回退。

## 验证

- **步骤 4 冒烟测试：** `npx @modelcontextprotocol/inspector http://127.0.0.1:17493/mcp`。调用 `voicebox.list_profiles`，然后调用 `voicebox.speak(text="hello from mcp")`。音频播放；生成出现在历史记录中，带有 `source="personality_speak"`（或如果我们添加则为新的 `source="mcp"`）。
- **REST 封装：** `curl -X POST http://127.0.0.1:17493/speak -d '{"text":"hi","profile":"Morgan"}'` — 相同的行为，相同的药丸界面。
- **每个客户端：** 使用不同的 `X-Voicebox-Client-Id` 标头打开两个 Inspector 会话，在设置中将每个绑定到不同的配置文件，验证在没有 `profile` 参数的情况下使用不同的语音。
- **Claude Code 端到端（HTTP）：** `claude mcp add voicebox --transport http --url http://127.0.0.1:17493/mcp --header "X-Voicebox-Client-Id: claude-code"`，然后让 Claude Code 说话。药丸显示 `speaking: <profile>`，音频播放，捕获出现在历史记录中。
- **Stdio 回退：** 手动将设置中的 stdio 代码片段粘贴到客户端的配置中，验证相同的行为。在后端运行时使用 `VOICEBOX_CLIENT_ID=claude-code python -m backend.mcp_shim`；通过管道输入 tools/list JSON-RPC，验证 stdout 上的响应。
- **转录：** 指向 `/tmp/test.wav`；与 `POST /transcribe` 响应进行差异比较。
- **故障模式：** 在说话过程中杀死后端 — 垫片必须显示 JSON-RPC 错误，而不是死锁。当后端未运行时，HTTP 客户端应获得由客户端显示的明确的连接拒绝。

## 风险 / 未决决策

- **`fastmcp` 与 `mcp` 包名称** — 在 `pip install` 时确认；API 几乎相同，调整导入。
- **生命周期迁移** 触及关键路径（数据库初始化、任务队列、看门狗）。开发版和打包版构建都需要在之后进行冒烟测试。
- **垫片二进制文件大小** — 如果 `mcp` 引入了足够的依赖重量，使得 PyInstaller 输出变得尴尬，则回退到 Rust 垫片（Tauri shell 已经是 Rust；JSON-RPC 框架很简单）。
- **来源归属** — 考虑在 `Generation` 模型上使用 `source="mcp"`，或专用的 `originator_client` 列，如果 Captures 标签页应过滤 MCP 发起的生成。
- **`voicebox_transcribe` 中的 `audio_path`** — 目前仅限本地，但如果服务器绑定到 127.0.0.1 之外，我们需要将读取限制为 `data_dir` + 用户白名单。
- **认证** — 目前无（仅 127.0.0.1）。如果我们绑定到外部，通过 `~/.voicebox/secret` 的 bearer 令牌 + 通过垫片传输。
- **HTTP MCP 客户端支持** — 该计划以直接 HTTP 为主导。Claude Code、Cursor、Windsurf 和 VS Code MCP 扩展截至 2026 年都支持它，但如果我们发现一个重要客户端仅支持 stdio，我们仍有垫片回退准备就绪。
- **用于 Claude Desktop 的 `.mcpb` 桌面扩展**（v2 打磨）— Claude Desktop 支持一种可双击的扩展包格式。在 v1 发布后值得重新审视，以获得更简洁的安装；目前跳过，因为 Claude Desktop 不是主要用户（Claude Code + IDE 用户才是）。

## 关键文件

- `backend/app.py`
- `backend/routes/profiles.py`
- `backend/routes/speak.py`（新增）
- `backend/database/models.py`
- `backend/database/migrations.py`
- `backend/services/generation.py`
- `backend/build_binary.py`
- `tauri/src-tauri/tauri.conf.json`
- `tauri/src-tauri/src/main.rs`（端口常量 — 无更改，仅参考）
- `app/src/components/DictateWindow/DictateWindow.tsx`
- `app/src/components/CapturePill/CapturePill.tsx`
- `app/src/components/ServerSettings/`