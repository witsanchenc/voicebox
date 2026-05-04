<p align="center">
  <img src=".github/assets/icon-dark.webp" alt="Voicebox" width="120" height="120" />
</p>

<h1 align="center">Voicebox</h1>

<p align="center">
  <strong>开源 AI 语音工作室。</strong><br/>
  克隆任意声音。生成语音。在任何应用中听写。用你拥有的声音与智能体对话。<br/>
  完整的语音输入/输出栈，在你的本地机器上运行。
</p>

<p align="center">
  <a href="https://github.com/jamiepine/voicebox/releases">
    <img src="https://img.shields.io/github/downloads/jamiepine/voicebox/total?style=flat&color=blue" alt="下载量" />
  </a>
  <a href="https://github.com/jamiepine/voicebox/releases/latest">
    <img src="https://img.shields.io/github/v/release/jamiepine/voicebox?style=flat" alt="版本" />
  </a>
  <a href="https://github.com/jamiepine/voicebox/stargazers">
    <img src="https://img.shields.io/github/stars/jamiepine/voicebox?style=flat" alt="星标" />
  </a>
  <a href="https://github.com/jamiepine/voicebox/blob/main/LICENSE">
    <img src="https://img.shields.io/github/license/jamiepine/voicebox?style=flat" alt="许可证" />
  </a>
  <a href="https://deepwiki.com/jamiepine/voicebox">
    <img src="https://img.shields.io/static/v1?label=提问&message=DeepWiki&color=5B6EF7" alt="向 DeepWiki 提问" />
  </a>
</p>

<p align="center">
    <a href="https://trendshift.io/repositories/21213" target="_blank"><img src="https://trendshift.io/api/badge/repositories/21213" alt="jamiepine%2Fvoicebox | Trendshift" style="width: 250px; height: 55px;" width="250" height="55"/></a>
</p>

<p align="center">
  <a href="https://voicebox.sh">voicebox.sh</a> •
  <a href="https://docs.voicebox.sh">文档</a> •
  <a href="#download">下载</a> •
  <a href="#features">功能特性</a> •
  <a href="#api">API</a> •
  <a href="docs/content/docs/overview/troubleshooting.mdx">故障排除</a>
</p>

<br/>

<p align="center">
  <a href="https://voicebox.sh">
    <img src="landing/public/assets/app-screenshot-1.webp" alt="Voicebox 应用截图" width="800" />
  </a>
</p>

<p align="center">
  <em>点击上方图片在 <a href="https://voicebox.sh">voicebox.sh</a> 观看演示视频</em>
</p>

<br/>

<p align="center">
  <img src="landing/public/assets/app-screenshot-2.webp" alt="Voicebox 截图 2" width="800" />
</p>

<p align="center">
  <img src="landing/public/assets/app-screenshot-3.webp" alt="Voicebox 截图 3" width="800" />
</p>

<br/>

## Voicebox 是什么？

Voicebox 是一个**本地优先的 AI 语音工作室** —— 一个集成了 **ElevenLabs** 和 **WisprFlow** 功能的免费开源替代品。从几秒钟的音频中克隆声音，在 7 个 TTS 引擎中支持 23 种语言生成语音，使用全局热键在任何文本字段中听写，并为你选择的任何支持 MCP 的 AI 智能体赋予声音。

目前的两大云服务商分别占据语音输入/输出循环的两端 —— ElevenLabs 负责输出，WisprFlow 负责输入。Voicebox 两者兼顾，通过一个捆绑的本地 LLM 进行精炼和按配置文件设置角色，将它们连接起来，并在你的机器上运行所有功能。

- **完全隐私** —— 模型、语音数据和捕获内容永远不会离开你的机器
- **7 个 TTS 引擎** —— Qwen3-TTS、Qwen CustomVoice、LuxTTS、Chatterbox Multilingual、Chatterbox Turbo、HumeAI TADA 和 Kokoro
- **语音克隆和预设声音** —— 从参考样本进行零样本克隆，或通过 Kokoro 和 Qwen CustomVoice 使用 50 多个精选预设声音
- **23 种语言** —— 从英语到阿拉伯语、日语、印地语、斯瓦希里语等
- **后处理效果** —— 音高偏移、混响、延迟、合唱、压缩和滤波器
- **富有表现力的语音** —— 通过 Chatterbox Turbo 支持副语言标签如 `[laugh]`、`[sigh]`、`[gasp]`；通过 Qwen CustomVoice 支持自然语言交付控制
- **无限长度** —— 对脚本、文章和章节进行自动分块和交叉淡入淡出
- **故事编辑器** —— 用于对话、播客和叙事的多轨时间线
- **语音输入** —— 全局听写热键，支持按讲和切换模式，macOS 上经过无障碍验证的自动粘贴，每个文本字段内的应用内麦克风，基于 Whisper 的 STT
- **智能体语音输出** —— 一次工具调用 (`voicebox.speak`) 即可让任何支持 MCP 的智能体（Claude Code、Cursor、Cline）用你克隆的声音与你对话
- **语音角色** —— 为任何语音配置文件附加一个自由形式的角色，然后通过捆绑的本地 LLM 进行撰写、重写或回复 —— 智能体可以通过 MCP 调用相同的模式
- **API 优先** —— REST API 加上内置的 MCP 服务器，用于将语音输入/输出集成到你自己的应用和智能体中
- **原生性能** —— 使用 Tauri (Rust) 构建，而非 Electron
- **随处运行** —— macOS (MLX/Metal)、Windows (CUDA)、Linux、AMD ROCm、Intel Arc、Docker

---

## 下载

| 平台                    | 下载                                                       |
| ----------------------- | ---------------------------------------------------------- |
| macOS (Apple Silicon)   | [下载 DMG](https://voicebox.sh/download/mac-arm)           |
| macOS (Intel)           | [下载 DMG](https://voicebox.sh/download/mac-intel)         |
| Windows                 | [下载 MSI](https://voicebox.sh/download/windows)           |
| Docker                  | `docker compose up`                                        |

> **[查看所有二进制文件 →](https://github.com/jamiepine/voicebox/releases/latest)**

> **Linux** —— 预构建的二进制文件尚不可用。请参阅 [voicebox.sh/linux-install](https://voicebox.sh/linux-install) 获取从源代码构建的说明。

> **遇到问题？** 请参阅[故障排除指南](docs/content/docs/overview/troubleshooting.mdx)了解常见的安装、生成、模型下载和 GPU 问题。

---

## 功能特性

### 多引擎语音克隆

七个 TTS 引擎各有优势，可按生成任务切换：

| 引擎                           | 语言数 | 优势                                                                                                                                    |
| ------------------------------ | ------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| **Qwen3-TTS** (0.6B / 1.7B)   | 10     | 高质量多语言克隆，交付指令（"说慢点"、"耳语"）                                                                                          |
| **Qwen CustomVoice**           | 10     | 9 个精选预设声音，支持自然语言交付控制 —— 无需参考音频                                                                                  |
| **LuxTTS**                     | 英语   | 轻量级（~1GB VRAM），48kHz 输出，CPU 上 150 倍实时速度                                                                                  |
| **Chatterbox Multilingual**    | 23     | 最广泛的语言覆盖 —— 阿拉伯语、丹麦语、芬兰语、希腊语、希伯来语、印地语、马来语、挪威语、波兰语、斯瓦希里语、瑞典语、土耳其语等          |
| **Chatterbox Turbo**           | 英语   | 快速的 350M 模型，支持副语言情感/声音标签                                                                                               |
| **TADA** (1B / 3B)             | 10     | HumeAI 语音-语言模型 —— 700 秒以上连贯音频，文本-声学双对齐                                                                             |
| **Kokoro**                     | 8      | 50 个精选预设声音，小巧的 82M 模型，快速的 CPU 推理                                                                                     |

### 情感与副语言标签

只有 **Chatterbox Turbo** 能解释像 `[laugh]` 和 `[sigh]` 这样的副语言标签。Qwen3-TTS、LuxTTS、Chatterbox Multilingual 和 HumeAI TADA 会将其作为文字逐字朗读。

选择 **Chatterbox Turbo** 后，在文本输入框中键入 `/` 可打开标签插入器，并在语音中内联添加表达性标签：

`[laugh]` `[chuckle]` `[gasp]` `[cough]` `[sigh]` `[groan]` `[sniff]` `[shush]` `[clear throat]`

### 后处理效果

由 Spotify 的 `pedalboard` 库驱动的 8 种音频效果。在生成后应用，实时预览，构建可重用的预设。

| 效果             | 描述                                       |
| ---------------- | ------------------------------------------ |
| 音高偏移         | 向上或向下最多 12 个半音                   |
| 混响             | 可配置的房间大小、阻尼、湿/干混合          |
| 延迟             | 回声，可调节时间、反馈和混合               |
| 合唱 / 镶边      | 调制延迟，产生金属或丰满的质感             |
| 压缩器           | 动态范围压缩                               |
| 增益             | 音量调整（-40 到 +40 dB）                  |
| 高通滤波器       | 移除低频                                   |
| 低通滤波器       | 移除高频                                   |

内置 4 个预设（机器人音、收音机音、回声室音、深沉嗓音），并支持自定义预设。效果可以按配置文件分配为默认值。

### 无限生成长度

文本在句子边界自动分割，每个块独立生成，然后交叉淡入淡出在一起。适用于所有引擎。

- 可配置的自动分块限制（100–5,000 字符）
- 交叉淡入淡出滑块（0–200ms）实现平滑过渡
- 最大文本长度：50,000 字符
- 智能分割尊重缩写、中日韩标点符号和 `[tags]`

### 生成版本

每次生成都支持多个版本，并带有来源追踪：

- **原始版** —— 干净的 TTS 输出，始终保留
- **效果版** —— 从任何源版本应用不同的效果链
- **录音版** —— 使用新种子重新生成以获得变化
- **来源追踪** —— 每个版本记录其谱系
- **收藏** —— 标记生成的星标以便快速访问

### 异步生成队列

生成是非阻塞的。提交后即可立即开始输入下一个。

- 串行执行队列防止 GPU 争用
- 实时 SSE 状态流式传输
- 失败的生成可以重试
- 崩溃导致的陈旧生成在启动时自动恢复

### 语音配置文件管理

- 从音频文件创建配置文件或直接在应用内录制
- 导入/导出配置文件以共享或备份
- 支持多个样本以获得更高质量的克隆
- 每个配置文件的默认效果链
- 使用描述和语言标签进行组织

### 故事编辑器

用于对话、播客和叙事的多语音时间线编辑器。

- 支持拖放的多轨合成
- 内联音频修剪和分割
- 带同步播放头的自动播放
- 每个轨道片段的版本固定

### 全局听写与语音输入

语音输入/输出循环的另一半。在系统任意位置按住热键，说话，松开 —— 在 macOS 上，转录文本会直接粘贴到焦点文本字段中。或者点击任意 Voicebox 文本输入框上的麦克风，直接在应用内听写。

- **可配置的组合键绑定** —— 按住说话和点击切换的组合键，每个都可以在应用内的组合键选择器中重新绑定。按住说话时，在按住期间点击 `Space` 会升级为切换会话，而音频不会中断
- **目标感知粘贴 (macOS)** —— 通过无障碍验证注入到焦点文本字段，具有原子级剪贴板保存/恢复功能，因此你的剪贴板不会被覆盖
- **首次运行权限 UX** —— 应用内引导带你完成 macOS 无障碍和输入监控授权，并带有系统设置的深层链接
- **应用内麦克风按钮** 位于每个 Voicebox 文本字段上 —— 生成表单、配置文件描述、故事标题，任何你输入的地方
- **LLM 精炼** —— 在粘贴前可选地清理嗯、口吃和错误开头
- **屏幕药丸** —— 浮动覆盖层，显示 `recording`、`transcribing`、`refining` 和 `speaking` 状态。智能体与你说话时也使用相同的药丸，因此循环的两个方向共享一个心智模型

### 语音转文本

Voicebox 运行 OpenAI Whisper 进行转录 —— 与支持听写、捕获标签页和 `/transcribe` API 的模型相同。根据你的平台，在 MLX (Apple Silicon) 或 PyTorch (CUDA / ROCm / DirectML / CPU) 上运行。

| 大小                            | 说明                                              |
| ------------------------------- | ------------------------------------------------- |
| Base / Small / Medium / Large   | 标准 Whisper 质量阶梯                             |
| Turbo                           | 比 Whisper Large 快约 8 倍，质量损失极小          |

更多引擎（Parakeet v3、Qwen3-ASR）正在规划中 —— 请参阅[路线图](#roadmap)。

### 捕获

每次听写、应用内录制和上传的音频文件都会进入捕获标签页 —— 原始音频与转录文本配对，始终保留。

- **重放、重新转录、精炼** —— 使用任何 Whisper 大小重新运行 STT，或使用不同标志（填充词清理、自我纠正移除、技术术语保留）通过本地 LLM 重新运行原始转录文本
- **内联编辑** —— 调整转录文本并在失焦时保存
- **作为语音配置文件播放** —— 一键将任何捕获内容转换为带有克隆声音的语音
- **提升为语音样本** —— 将捕获内容的音频 + 转录文本用作任何语音配置文件上的参考样本
- **本地捕获存储** —— 原始音频和转录文本保留在你的 Voicebox 数据目录中，设置中带有文件夹快捷方式

### 智能体语音输出

每个智能体都有一个声音。一次工具调用，任何支持 MCP 的智能体就可以用你克隆的声音与你对话 —— 任务完成、提问、通知。听写时出现的药丸在智能体说话时也会出现，因此你始终能看到你的机器正在输出什么。

```ts
// 在任何支持 MCP 的智能体中：
await voicebox.speak({
  text: "部署完成。",
  profile: "Morgan",
});
```

也作为 `POST /speak` 暴露，适用于任何不支持 MCP 的场景 —— ACP、A2A、Shell 脚本、自定义框架。

- **双向药丸** —— `recording`、`transcribing`、`refining` 和 `speaking` 都是同一操作系统级覆盖层的状态，因此听写和智能体语音共享一个界面
- **每个智能体的语音绑定** —— 在 **设置 → MCP** 中，将 Claude Code 绑定到 Morgan，将 Cursor 绑定到 Scarlett，这样你不用看就能知道是哪个智能体在说话。每个客户端的 `last_seen_at` 时间戳确认安装确实生效
- **始终可见** —— 没有静默的后台 TTS；每次智能体发起的说话都会在整个持续时间内显示带有语音配置文件名称的药丸
- **HTTP + stdio 传输** —— 在 Claude Code / Cursor / Windsurf / VS Code MCP 中安装为 URL，或让仅支持 stdio 的客户端指向捆绑的 `voicebox-mcp` 二进制文件

### 语音角色

为任何语音配置文件附加一个自由形式的角色 —— 这个声音是谁，他们如何说话，他们关心什么。当设置了角色时，生成框上会出现两个操作，由完全本地运行的捆绑 Qwen3 LLM 驱动。

- **撰写** —— 一个洗牌按钮，将一句符合角色的新台词放入文本区域；编辑并朗读，或再次点击以获取不同的版本
- **按角色说话** —— 一个切换开关，在 TTS 之前将你的输入文本通过角色 LLM 路由，以他们的声音重写

智能体可以通过向 `voicebox.speak` 传递 `personality: true` 参数，通过 MCP 访问相同的重写路径，将该工具转变为文本输入 → 角色 LLM → TTS 管道。相同的 LLM 支持听写的精炼步骤 —— 应用内一个 LLM，一个模型缓存，一个 GPU 内存占用。

**本地 LLM 选项：** Qwen3 0.6B / 1.7B / 4B，与 TTS 运行时共享（Apple Silicon 上为 MLX，其他平台为 PyTorch）。

用例：智能体开发循环（听写一个问题，用克隆的声音听到答案）、游戏和叙事工具的交互式角色、无法用原声说话的人的语音辅助。

### 模型管理

- 按模型卸载以释放 GPU 内存，无需删除下载
- 通过 `VOICEBOX_MODELS_DIR` 自定义模型目录
- 带进度追踪的模型文件夹迁移
- 下载取消/清除界面

### GPU 支持

| 平台                      | 后端              | 说明                                          |
| ------------------------- | ----------------- | --------------------------------------------- |
| macOS (Apple Silicon)     | MLX (Metal)       | 通过神经引擎快 4-5 倍                         |
| Windows / Linux (NVIDIA)  | PyTorch (CUDA)    | 从应用内自动下载 CUDA 二进制文件              |
| Linux (AMD)               | PyTorch (ROCm)    | 自动配置 HSA_OVERRIDE_GFX_VERSION             |
| Windows (任意 GPU)        | DirectML          | 通用的 Windows GPU 支持                       |
| Intel Arc                 | IPEX/XPU          | Intel 独立 GPU 加速                           |
| 任意                      | CPU               | 随处可用，但速度较慢                          |

---

## API

Voicebox 暴露了一个 REST API，用于将语音输入/输出集成到你自己的应用和智能体中。

```bash
# 生成语音
curl -X POST http://127.0.0.1:17493/generate \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world", "profile_id": "abc123", "language": "en"}'

# 智能体语音输出 —— 任何应用或脚本都可以用克隆的声音说话
curl -X POST http://127.0.0.1:17493/speak \
  -H "Content-Type: application/json" \
  -H "X-Voicebox-Client-Id: my-script" \
  -d '{"text": "部署完成。", "profile": "Morgan"}'

# 转录音频文件
curl -X POST http://127.0.0.1:17493/transcribe \
  -F "audio=@recording.wav" \
  -F "model=whisper-turbo"

# 列出语音配置文件
curl http://127.0.0.1:17493/profiles
```

`POST /speak` 接受 `profile` 作为名称（不区分大小写）或 ID，并通过与 MCP 工具相同的优先级解析：显式参数 → 每个客户端绑定 → `capture_settings.default_playback_voice_id`。

### MCP 服务器

Voicebox 附带一个内置的**模型上下文协议**服务器，因此任何支持 MCP 的智能体（Claude Code、Cursor、Windsurf、Cline、VS Code MCP 扩展）都可以说话、转录以及浏览捕获内容和配置文件。

**Claude Code 一行命令：**

```
claude mcp add voicebox \
  --transport http \
  --url http://127.0.0.1:17493/mcp \
  --header "X-Voicebox-Client-Id: claude-code"
```

**任何 HTTP MCP 客户端**（Cursor、Windsurf、VS Code 等）：

```json
{
  "mcpServers": {
    "voicebox": {
      "url": "http://127.0.0.1:17493/mcp",
      "headers": { "X-Voicebox-Client-Id": "cursor" }
    }
  }
}
```

**Stdio 回退** 适用于不支持 HTTP MCP 的客户端 —— 指向应用内捆绑的 `voicebox-mcp` 二进制文件：

```json
{
  "mcpServers": {
    "voicebox": {
      "command": "/Applications/Voicebox.app/Contents/MacOS/voicebox-mcp",
      "env": { "VOICEBOX_CLIENT_ID": "claude-desktop" }
    }
  }
}
```

提供四个工具：`voicebox.speak`、`voicebox.transcribe`、`voicebox.list_captures`、`voicebox.list_profiles`。每个客户端的语音绑定在 **Voicebox → 设置 → MCP** 中管理。请参阅[完整 MCP 指南](docs/content/docs/overview/mcp-server.mdx)了解工具签名、解析优先级、说话药丸合约和安全说明。

```ts
// 在任何支持 MCP 的智能体中：
await voicebox.speak({
  text: "测试通过。可以合并。",
  profile: "Morgan",      // 可选 —— 回退到每个客户端绑定
  personality: true,      // 可选 —— 首先通过配置文件的角色 LLM 重写文本
});
```

**用例：** 智能体开发循环（语音输入，语音输出）、游戏对话、播客制作、无障碍工具、语音助手、内容自动化。

完整 API 文档可在 `http://127.0.0.1:17493/docs` 获取。

---

## 技术栈

| 层               | 技术                                                                              |
| ---------------- | --------------------------------------------------------------------------------- |
| 桌面应用         | Tauri (Rust)                                                                      |
| 前端             | React, TypeScript, Tailwind CSS                                                   |
| 状态管理         | Zustand, React Query                                                              |
| 后端             | FastAPI (Python)                                                                  |
| TTS 引擎         | Qwen3-TTS, Qwen CustomVoice, LuxTTS, Chatterbox, Chatterbox Turbo, TADA, Kokoro   |
| STT              | Whisper / Whisper Turbo (PyTorch 或 MLX)                                          |
| 本地 LLM         | Qwen3 (0.6B / 1.7B / 4B)，与 TTS / STT 共享运行时                                |
| MCP 服务器       | FastMCP 挂载在 `/mcp` (Streamable HTTP) + 捆绑的 stdio shim 二进制文件            |
| 原生桥接         | Rust (在 Tauri 内部) 用于全局热键、粘贴注入、焦点自省                            |
| 效果             | Pedalboard (Spotify)                                                              |
| 推理             | MLX (Apple Silicon) / PyTorch (CUDA/ROCm/XPU/CPU)                                 |
| 数据库           | SQLite                                                                            |
| 音频             | WaveSurfer.js, librosa                                                            |

---

## 路线图

| 功能                                | 说明                                                                              |
| ----------------------------------- | --------------------------------------------------------------------------------- |
| **Windows / Linux 自动粘贴**        | 听写粘贴功能对等 —— Windows 上使用 `SendInput`，Linux 上使用 `uinput` / AT-SPI    |
| **STT 引擎扩展**                    | Parakeet v3 和 Qwen3-ASR 加入 Whisper —— 50 多种语言，更好的非英语质量            |
| **管道路由**                        | 可配置的源 → 转换 → 接收器链，支持 webhook + MCP 接收器和预设编辑器               |
| **流式转录**                        | WebSocket `/transcribe/stream` 用于说话时的部分转录                               |
| **端到端语音 LLM**                  | Moshi, GLM-4-Voice, Qwen2.5 Omni —— 真正的语音到语音，中间无文本                  |
| **语音设计**                        | 从文本描述创建新声音                                                              |
| **长时捕获**                        | 双流录音机（麦克风 + 系统音频），带摘要 LLM 转换                                  |
| **平台接收器**                      | Apple Notes、Obsidian 和其他可选集成                                               |
| **插件架构**                        | 使用自定义模型、转换和接收器进行扩展                                              |
| **移动端伴侣**                      | 从手机控制 Voicebox                                                               |

有关**完整的工程状态、开放问题分类和优先级工作队列**，请参阅 [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) —— 一个动态文档，追踪已发布、进行中、评估中的候选 TTS 引擎，以及我们接受或搁置特定集成的原因。

---

## 开发

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 获取详细的设置和贡献指南。

### 快速开始

```bash
git clone https://github.com/jamiepine/voicebox.git
cd voicebox

just setup   # 创建 Python 虚拟环境，安装所有依赖
just dev     # 启动后端 + 桌面应用
```

安装 [just](https://github.com/casey/just)：`brew install just` 或 `cargo install just`。运行 `just --list` 查看所有命令。

**前置要求：** [Bun](https://bun.sh)、[Rust](https://rustup.rs)、[Python 3.11+](https://python.org)、[Tauri 前置要求](https://v2.tauri.app/start/prerequisites/)，以及 macOS 上的 [Xcode](https://developer.apple.com/xcode/)。

仓库根目录下附带一个预配置的 `.mcp.json` —— 在此检出目录中运行 Claude Code 时，一旦开发应用运行，它会自动拾取 Voicebox MCP 工具。

### 本地构建

```bash
just build          # 构建 CPU 服务器二进制文件 + Tauri 应用
just build-local    # (Windows) 构建 CPU + CUDA 服务器二进制文件 + Tauri 应用
```

### 添加新的语音模型

多引擎架构使得添加新的 TTS 引擎变得简单。一份[逐步指南](docs/content/docs/developer/tts-engines.mdx)涵盖了完整流程：依赖研究、后端协议实现、前端接线和 PyInstaller 打包。

该指南针对 AI 编码智能体进行了优化。一个[智能体技能](.agents/skills/add-tts-engine/SKILL.md)可以接收模型名称并自主处理整个集成 —— 你只需在本地测试构建。

### 项目结构

```
voicebox/
├── app/              # 共享的 React 前端
├── tauri/            # 桌面应用 (Tauri + Rust)
├── web/              # Web 部署
├── backend/          # Python FastAPI 服务器
├── landing/          # 营销网站
└── scripts/          # 构建与发布脚本
```

---

## 贡献

欢迎贡献！请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 了解指南。

1. Fork 本仓库
2. 创建功能分支
3. 进行你的更改
4. 提交 Pull Request（拉取请求）

## 安全

发现安全漏洞？请负责任地报告。详情请参阅 [SECURITY.md](SECURITY.md)。

---

## 许可证

MIT 许可证 —— 详情请参阅 [LICENSE](LICENSE)。

---

<p align="center">
  <a href="https://voicebox.sh">voicebox.sh</a>
</p>