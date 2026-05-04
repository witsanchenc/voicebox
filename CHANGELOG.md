<!-- 此文件在发布工作流期间自动编译。 -->
<!-- 请勿手动编辑 — 您的更改将被覆盖。 -->
<!-- 要更新草稿：请让 agent 使用 draft-release-notes 技能。 -->
<!-- 要最终确定发布版本：请让 agent 使用 release-bump 技能。 -->

# 更新日志

## [0.5.0] - 2026-04-22

**Capture 版本发布。** Voicebox 不再仅仅是一个语音克隆工作室，而是一个完整的 AI 语音工作室。在您机器上的任何位置按住一个按键，说话，松开 — 转录文本便会出现在当前聚焦的文本字段中。翻转这个基本模式，任何支持 MCP 的 agent（代理）— Claude Code、Cursor、Spacebot — 都可以通过屏幕上的药丸状指示器，用您克隆的某个声音进行回话。一个本地 LLM（大语言模型）位于两者之间，确保转录文本干净整洁，并且语音配置文件可以携带个性，在说话前重塑 agent 所说的内容。

### 听写 — 随处说话，随处粘贴

- **全局热键捕获。** 在您机器上的任何位置按住一个可自定义的组合键（默认：macOS 上为右 Cmd + 右 Option，Windows 上为右 Ctrl + 右 Shift），说话，松开。一个浮动的屏幕药丸状指示器会引导您完成录制 → 转录 → 优化 → 完成，并带有实时计时器。转录文本以干净文本的形式呈现。
- **一键通和切换模式，各有其组合键。** 默认的切换组合键是在一键通组合键的基础上增加了空格键。按住 PTT 并在按住期间轻点空格键，可将按住模式升级为免提会话，且录制不会中断。
- **自动粘贴到聚焦的应用。** 转录完成后，Voicebox 会合成一个粘贴操作，将内容粘贴到您开始组合键时拥有焦点的文本字段中 — 而不是您说话时焦点漂移到的任何位置。适用于 Dvorak / AZERTY 键盘布局。您的剪贴板会在操作前保存，并在操作后恢复。
- **组合键选择器 UI。** 通过“设置”→“捕获”自定义任一组合键，只需按住您想要的按键即可。左/右修饰键徽章会显示按键是左变体还是右变体。
- **默认设置不会妨碍您。** macOS 默认设置会避免使用左手 Cmd+Option 组合键，这样与之冲突的系统快捷键仍归您所有。Windows 默认设置会绕过德语/法语/西班牙语键盘布局上的 AltGr 冲突。
- **辅助功能权限范围明确。** 如果未授予 macOS 辅助功能权限，听写功能仍可运行，转录文本仍会显示在“捕获”选项卡中 — 仅禁用合成粘贴。权限提示内联显示在自动粘贴切换开关旁边，而非作为全局横幅。

### 个性 — 为自己代言的语音配置文件

语音配置文件现在带有一个可选的**个性** — 一段关于该声音是谁的自由格式描述，最多 2000 个字符。设置后，生成按钮旁边会出现两个新控件，每个都由一个全新的、完全在本地运行的 Qwen3 LLM 驱动：

- **撰写** — 随机按钮会在文本区域中生成一句符合角色设定的新句子。再次点击可获得更多变化，说话前可进行编辑。
- **角色化说话** — 魔法棒切换开关会在 TTS（文本转语音）之前，将您的输入通过个性 LLM 进行处理，保留每一个想法，但以角色的声音呈现。

同一个 LLM 还兼任优化模型，因此应用中只有一个本地 LLM，而不是两个。

**API 接口。** `POST /generate`、`POST /speak` 以及 MCP `voicebox.speak` 工具接受 `personality: bool` 参数。`POST /profiles/{id}/compose` 为随机按钮提供支持。MCP 客户端绑定带有一个 `default_personality: bool` 参数，当未显式传递 `personality` 时应用。

### Agent（代理）— 任何支持 MCP 的 agent 都能获得声音

Voicebox 在 `http://127.0.0.1:17493/mcp` 提供了一个内置的**模型上下文协议**服务器，因此 Claude Code、Cursor、Windsurf、Cline、VS Code MCP 扩展 — 任何支持 MCP 的 agent — 都可以调用您本地的 Voicebox 安装。提供了四个带点号名称的工具：

- **`voicebox.speak`** — 使用任何语音配置文件朗读文本，可选的 `personality: true` 参数可先通过配置文件的个性 LLM 进行处理
- **`voicebox.transcribe`** — 对 base64 数据块或绝对本地路径进行 Whisper 转录。路径模式仅限于回环调用者，因此绑定在 `0.0.0.0` 上的 Voicebox 不会同时充当未经身份验证的任意本地文件读取原语。
- **`voicebox.list_captures`** — 最近的捕获及其转录文本
- **`voicebox.list_profiles`** — 可用的语音配置文件（克隆 + 预设）

- **可流式 HTTP 作为主要传输方式。** Cursor / Windsurf / VS Code / Claude Code 均开箱即用 — 放入一个包含 URL 和 `X-Voicebox-Client-Id` 头的 `mcpServers` 块即可。
- **为不支持 HTTP MCP 的客户端提供 Stdio 垫片。** 一个 `voicebox-mcp` 二进制文件作为 Tauri 侧车程序内置于应用包中。设置页面会渲染安装代码片段，并预先填充正确的绝对路径。
- **按客户端绑定声音。** 将 Claude Code 绑定到 Morgan，Cursor 绑定到 Scarlett，Cline 绑定到它自己的声音 — 当调用 `speak` 时未指定显式 `profile`，`X-Voicebox-Client-Id` 头会解析为绑定的声音。在**设置 → MCP** 中管理。
- **配置文件解析优先级。** 显式 `profile` 参数（名称或 ID，不区分大小写）→ 按客户端绑定 → 来自 `capture_settings.default_playback_voice_id` 的全局默认值 → 错误并指向设置页面。
- **说话药丸指示器。** Agent 发起的语音会显示与听写相同的屏幕药丸指示器，处于 `speaking` 状态，并显示配置文件名称和计时器。静默后台 TTS 存在信任风险 — 药丸指示器始终显示您的机器正在输出什么。
- **`POST /speak` REST 包装器。** 为 shell 脚本、ACP、A2A、GitHub Actions 或任何非 MCP 原生的事物提供相同的代码路径和声音解析。

**Claude Code 一行命令：**

```
claude mcp add voicebox --transport http --url http://127.0.0.1:17493/mcp --header "X-Voicebox-Client-Id: claude-code"
```

### 优化

一个干净的转录文本需要的不仅仅是 Whisper。每次捕获都会流经一个小型 Qwen3 LLM，它会去除填充词、修正标点，并可选择性地重写自我修正 — 全部在设备上完成。

- **在 LLM 看到转录文本之前进行循环剥离。** Whisper 的“感谢观看感谢观看感谢观看……”幻觉循环会在六个相同令牌的阈值（不区分大小写）处被折叠，这样小型优化模型就无法将其回显。覆盖范围包括单字运行、多词短语、CJK 字符运行和日语强调模式；合法的重复（“不，不，不，不，不”）不会超过阈值。
- **每次捕获的标志快照。** `smart_cleanup`、`self_correction` 和 `preserve_technical` 存储在每次捕获上，因此可以在不丢失原始转录文本的情况下，稍后使用不同的标志重新运行优化。
- **模型选择器** — Qwen3 0.6B（400 MB，非常快）、1.7B（1.1 GB，快）、4B（2.5 GB，全质量）。0.6B 为默认值；对于包含代码标识符的转录文本，1.7B 是最佳选择。

### 捕获选项卡 + 设置

设置 → 捕获现在是整个听写流程的大本营：

- **听写**：全局快捷键切换、一键通组合键选择器、切换组合键选择器、实时药丸指示器预览、自动粘贴到聚焦字段（带有内联辅助功能提示）。
- **转录**：模型选择器（Whisper Base / Small / Medium / Large / Turbo）、语言锁定。
- **优化**：自动优化切换、模型选择器、智能清理、移除自我修正、保留技术术语。
- **播放**：捕获选项卡“播放为”操作的默认声音 — 从拆分按钮中选择声音会在选项卡切换和重启后持续保留。
- **存储**：捕获文件夹快速打开。

### 故事 — 时间线编辑器

故事选项卡从 TTS 序列器升级为真正的 timeline editor（时间线编辑器）。底层仍然是生成行，但剪辑现在可以与导入的音频、每个剪辑的音量以及灵活的音轨堆栈组合。

- **导入外部音频。** 将音乐文件拖放到故事内容区域，或从新增的“导入音频”剪辑添加弹出窗口中选择一个。接受的格式：wav / mp3 / flac / ogg / m4a / aac / webm，上限为 200 MB。导入的剪辑显示其文件名而不是配置文件名称，并跳过重新生成/版本选择器控件 — 因为没有什么可重新生成的。
- **每个剪辑的音量。** 剪辑编辑工具栏中的 `Volume2` 图标会打开一个 0–200% 的滑块。调整会实时应用并影响导出。拆分和复制操作会将音量设置带入新剪辑。
- **重新生成** 既可以从剪辑的聊天列表下拉菜单中触发，也可以从音轨编辑器工具栏中触发。它会通过历史选项卡使用的相同路径重新运行底层生成，并在全局待处理集中跟踪完成状态。
- **在时间线上方或下方添加空音轨**，通过最顶部标签单元格顶部和最底部标签单元格底部的微小 `+` 条实现。在标签列中保持固定，以便跟随水平滚动。
- **缩放条跟踪项目。** 最小范围是可见 10 秒（放大上限），最大范围是整个项目（缩小上限），默认值为 60 秒。+/- 按钮和滚动条边缘拖动手柄都会限制在这些动态边界内。

### 界面

- **主题选择器。** 在**设置 → 通用**中提供浅色/深色/系统选项，并在会话之间持久保留。系统模式会监听操作系统级别的外观变化，并实时切换，无需重启。
- **捕获上的可擦洗波形播放器。** 捕获详情卡片现在嵌入了 WaveSurfer 波形，支持点击定位和当前/总时间戳对，取代了静态的时长标签。
- **捕获药丸指示器浅色模式。** 屏幕药丸指示器获得了专用的浅色调色板，以便在明亮的窗口上保持清晰可读。
- **捕获设置侧边栏中的就绪检查清单。** 与捕获空状态使用的相同的六项检查清单会镜像到设置 → 捕获中，这样红色门就不会隐藏在绿色切换开关后面。一旦所有门都变绿，清单就会隐藏。仅限 macOS 的行（输入监控、辅助功能）在 Windows 和 Linux 上完全隐藏。

### Windows 对等性

Windows 上相同的听写流程。右手默认组合键（Ctrl+Shift）避免了在 Ctrl+Alt 是组合键的键盘布局上发生 AltGr 冲突。焦点在组合键开始时被捕获，因此即使在转录/优化期间焦点漂移，粘贴操作也会落在原始字段中。

## [0.4.5] - 2026-04-22

针对模型加载时出现的“已启用离线模式”崩溃的第二个热修复。0.4.4 版本回退了推理路径的离线保护，但在加载路径上保留了相同的陷阱，因此更新到 0.4.4 的用户仍然会遇到该版本本应修复的确切错误（[#526](https://github.com/jamiepine/voicebox/issues/526)）。此版本移除了加载路径的保护，并修补了 transformers 分词器加载，使其能够从根源上抵御 HuggingFace 元数据故障，因此此类错误不会再次发生。

### 可靠性

- **加载不再因“已启用离线模式”而失败**（[#530](https://github.com/jamiepine/voicebox/pull/530)，修复了 [#526](https://github.com/jamiepine/voicebox/issues/526)）。transformers 4.57.x 在 `AutoTokenizer.from_pretrained` 内部（通过 `_patch_mistral_regex`）添加了一个无条件的 `huggingface_hub.model_info()` 调用，该调用针对每个非本地仓库加载都会运行，无论缓存状态如何，也无论目标模型是否实际上是 Mistral 变体。来自 0.4.2 的加载时 `HF_HUB_OFFLINE` 保护在 0.4.4 移除了之前掩盖问题的推理路径保护后，将其变成了缓存在线用户的硬崩溃。修复方法包装了 `_patch_mistral_regex`，以便捕获来自 HF 元数据检查的任何异常，并原样返回分词器 — 匹配非 Mistral 仓库的成功路径行为。该包装器在 `backend.backends` 导入时安装，因此它涵盖了 Windows、Linux 和 CUDA 上的 Qwen Base、Qwen CustomVoice、TADA 以及每个其他基于 transformers 的引擎。移除了加载时的 `force_offline_if_cached` 保护 — 在包装器就位的情况下，它们提供零价值，并且只会冒重新引入相同故障模式的风险。
- **无网络时生成不再有 30 秒暂停。** 0.4.4 中被称为已知注意事项的 HuggingFace 元数据超时问题已通过相同的补丁解决；离线用户不再需要等待检查超时才能完成加载。

## [0.4.4] - 2026-04-21

针对 0.4.3 中一个回归问题的热修复，该问题导致即使在线用户，生成和转录也可能直接失败并显示“已启用离线模式”。

### 可靠性

- **在线时推理不再因“已启用离线模式”而失败**（[#524](https://github.com/jamiepine/voicebox/pull/524)，回退了来自 [#503](https://github.com/jamiepine/voicebox/pull/503) 的推理路径保护）。0.4.3 将每个推理主体（`generate`、`transcribe`、`create_voice_clone_prompt`）包装在一个进程范围的 `HF_HUB_OFFLINE` 切换中，以阻止懒惰的 HuggingFace 查找在网络在推理过程中断开时挂起（[#462](https://github.com/jamiepine/voicebox/issues/462)）。该标志也会阻止合法的元数据调用（例如用于修订解析的 `HfApi().model_info`），因此在线用户开始看到生成直接失败。现在推理使用进程默认的 HF 状态运行。加载时的离线保护 — 并非回归问题的根源 — 保持不变。

**已知注意事项**：没有互联网连接的用户在推理过程中可能会遇到短暂的暂停，因为 HuggingFace 元数据查找会超时（通常约 30 秒，之后库会恢复）。计划在 0.4.5 中提供一个合适的离线模式切换开关。

## [0.4.3] - 2026-04-20

一个专注于两个影响用户可靠性的修复的补丁：macOS DMG 公证（解除了在 macOS 15 Sequoia 上 `brew install voicebox` 的障碍，并修复了旧款 Intel Mac 上虚假的“应用未签名”Gatekeeper 对话框）以及全新安装时的 Kokoro 日语语音初始化。

### macOS

- **DMG 现在已公证并盖章**（[#523](https://github.com/jamiepine/voicebox/pull/523)）。Tauri 的打包器会对 DMG 内部的 `.app` 进行公证，但会交付未经公证的 DMG 包装器本身。Gatekeeper 在 macOS 15 Sequoia 上会拒绝此操作（Homebrew Cask CI 在 arm 和 intel Sequoia 运行器上均失败已确认），并且在 Apple 的公证服务器速度慢或无法访问时，会在旧款 Intel Mac 上导致“应用未签名”对话框（[#509](https://github.com/jamiepine/voicebox/issues/509)）。发布工作流现在将每个 DMG 提交给 `notarytool`，盖章，使用 `spctl` 验证，并覆盖 `tauri-action` 上传的草稿发布资产。每个 macOS 任务增加约 5-10 分钟。

### 后端

- **全新安装时 Kokoro 日语语音不再崩溃**（[#521](https://github.com/jamiepine/voicebox/pull/521)，修复了 [#514](https://github.com/jamiepine/voicebox/issues/514)）。`misaki[ja]` 引入了 `fugashi`，它需要在磁盘上有一个 MeCab 词典。正在安装的 `unidic` 包不附带任何数据，并且需要一个约 526MB 的运行时下载，而 `just setup` 不会运行该下载（并且无论如何也无法在 PyInstaller 中存活）。已替换为 `unidic-lite`，它在其 wheel 中捆绑了一个与 MeCab 兼容的词典（约 50MB）。在 `build_binary.py` 中收集，以便冻结的构建能够获取 `unidic_lite/dicdir/`。

## [0.4.2] - 2026-04-20

此版本本地化了整个应用。英语、简体中文、繁体中文和日语在每一个选项卡、模态框、对话框和 toast 通知中实现了端到端连接 — 每个语言环境 559 个翻译键，经对等性验证。此外还有一批可靠性修复：离线模式现在真正保持离线，Chatterbox 接受它以前拒绝的参考样本，MLX Qwen 0.6B 指向正确的仓库，并且 macOS 系统音频在后台运行时也能正常工作。

### 国际化（[#508](https://github.com/jamiepine/voicebox/pull/508)）
- **i18next 基础**，带有应用内语言切换器，可在更改时重新渲染树 — 惰性加载的组件在未对 React 根节点进行显式键值更新时，会持有过时的字符串。
- **四个语言环境**全覆盖：英语、简体中文、繁体中文、日语。没有部分/英语回退界面。
- **每个用户可见界面均已翻译**：故事（列表、内容编辑器、对话框、toast 通知）、效果（列表、详情、链编辑器、内置预设名称）、声音（表格、搜索、检查器、创建/编辑模态框、音频样本面板）、音频通道（列表、对话框、设备选择器）、历史记录 + 故事下拉菜单、ProfileCard / ProfileList / HistoryTable，以及不受支持的模型提示。
- **相对日期**通过 `date-fns` 语言环境对象进行本地化（`3 days ago` → `3 天前` / `3 日前`）— `Intl.RelativeTimeFormat` 无法生成我们在历史记录表中使用的措辞。
- **开发构建版本后缀**（`v0.4.2 (dev)` / `(开发版)` / `(開發版)` / `(開発版)`）现在能感知语言环境。
- **所有四个语言环境共 559 个翻译键**。

### 可靠性
- **`HF_HUB_OFFLINE` 现在保护每个推理路径**（[#503](https://github.com/jamiepine/voicebox/pull/503)）— 某些引擎在启用离线模式时，仍会在首次加载时尝试进行 HuggingFace 元数据往返，导致在气隙网络或不稳定网络上挂起。
- **Chatterbox 参考样本现在经过预处理而非被拒绝**（[#502](https://github.com/jamiepine/voicebox/pull/502)）— 采样率或通道布局不符合预期的样本会被重新采样以匹配，而不是因不透明错误而失败。
- **MLX Qwen 0.6B 仓库路径已修复**（[#501](https://github.com/jamiepine/voicebox/pull/501)）— 现在指向已发布的 `mlx-community` 仓库，以便模型能在 Apple Silicon 上实际下载。
- **macOS 系统音频在后台运行时也能正常工作**（[#486](https://github.com/jamiepine/voicebox/pull/486)，关闭了 [#41](https://github.com/jamiepine/voicebox/issues/41)）— WKWebView 在应用失去焦点时会拆除音频会话，从而静默地终止系统音频捕获。
- **MLX 后端 `miniaudio` 依赖已锁定**（[#506](https://github.com/jamiepine/voicebox/pull/506)）— `mlx_audio.stt` 在运行时需要它，但没有其他东西传递性地引入它，因此 `--no-deps` 安装会在首次使用时中断。

### 着陆页 / 文档
- **新的 `/download` 页面**（[#487](https://github.com/jamiepine/voicebox/pull/487)）— 不再将首次访问者直接丢到 GitHub 发布列表。着陆页上的 API 示例代码片段也获得了准确性改进。
- **下载重定向在反向代理后正常工作**（[#498](https://github.com/jamiepine/voicebox/pull/498)）— 在解析特定平台的安装程序 URL 时，使用公共源而不是 `localhost`。
- **MDX 文档已根据多引擎后端进行审计**（[#484](https://github.com/jamiepine/voicebox/pull/484)）— 移除了过时的单引擎假设。
- **另外三个教程 + 移动端导航栏 / 首屏行动号召修复**（[#483](https://github.com/jamiepine/voicebox/pull/483)）。

### Linux
- **仍然不提供。** 重新启用的尝试（[#488](https://github.com/jamiepine/voicebox/pull/488)）已合并到 `main`，但 CI 在 `ubuntu-22.04` 上的 `tauri-action` 打包步骤中仍然挂起 — 在 `rpm` 打包后超过 25 分钟没有输出，即使设置了 `createUpdaterArtifacts: false` 和 `--bundles deb,rpm`。矩阵条目在 0.4.2 中再次被禁用；特定于 ubuntu 的设置步骤保留在工作流中，因此一旦我们确定挂起的原因，重新启用只需一行更改。下一个版本将再次尝试。

### 新贡献者
- [@shekharyv](https://github.com/shekharyv) — 反向代理后的下载重定向（[#498](https://github.com/jamiepine/voicebox/pull/498)）

## [0.4.1] - 2026-04-18

这是对 0.4.0 的快速跟进，重点在于让新引擎在实际的生产二进制文件中能够加载 — 此外还包括生成取消、Linux 系统音频捕获以及仓库的首次 PR 时类型检查。此版本中有五位首次贡献者。

0.4.0 引入了三个新的 TTS 引擎，但冻结的 PyInstaller 二进制文件遇到了几个在开发虚拟环境中不会出现的 Python 生态系统怪癖：`transformers` 在运行时打开 `.py` 源文件、`scipy.stats._distn_infrastructure` 遇到冻结导入器的 `NameError`，以及 `chatterbox-multilingual` 找不到其中文分词器词典。此版本一次性修补了所有这些问题。

### 冻结二进制文件的可靠性（[#438](https://github.com/jamiepine/voicebox/pull/438)）
- **Kokoro** 现在通过 `--collect-all kokoro` 将 `.py` 源文件与 `.pyc` 一起打包，以便 `transformers` 的 `_can_set_attn_implementation` 正则表达式扫描能够读取它们 — 之前 `FileNotFoundError: kokoro/modules.py` 会在生产构建中杀死 Kokoro 加载
- **Chatterbox Multilingual** 现在通过 `--collect-all spacy_pkuseg` 打包 `spacy_pkuseg/dicts/default.pkl` 和该包的原生 `.so` 扩展 — 之前中文分词器会在首次加载时因 `FileNotFoundError` 崩溃
- **scipy.stats._distn_infrastructure** — 新的运行时钩子将尾部的 `del obj`（在 PyInstaller 的冻结导入器下会引发 `NameError`，因为前面的列表推导式计算结果为空）源代码修补为 `globals().pop('obj', None)`，为每个依赖 librosa 的 TTS 引擎解除了 `librosa` → `scipy.signal` → `scipy.stats` 的阻塞
- **transformers.masking_utils** — 相同的运行时钩子强制设置 `_is_torch_greater_or_equal_than_2_6 = False`，以便选择较旧的 `sdpa_mask_older_torch` 路径；2.6+ 路径使用 `TransformGetItemToIndex()`，这是一个真实的 `torch._dynamo` 图变换，我们宽松的桩代码无法重现
- **torch._dynamo** — 无操作桩代码在 `transformers` 导入之前替换了真实模块，防止了阻止 Kokoro 和每个引入 `flex_attention` 的引擎的 `torch._numpy._ufuncs` 导入崩溃（`NameError: name 'name' is not defined`）
- `.spec` 路径现在相对于仓库而非绝对路径，因此生成的 spec 文件可在机器和 CI 之间移植

### 生成
- **取消排队或正在运行的生成**（[#444](https://github.com/jamiepine/voicebox/pull/444)）— 新的 `/generate/{id}/cancel` 端点和生成时历史记录行上的停止按钮。串行队列现在跟踪每个 ID 的状态（排队中 / 运行中 / 已取消），因此排队的作业在工作线程拾取之前被跳过，运行中的作业在运行中途被 `.cancel()` 取消；`run_generation` 捕获 `CancelledError` 并将行标记为 `failed`，并带有“已取消”错误。
- **旧版 `data/` 路径前缀解析**（[#440](https://github.com/jamiepine/voicebox/pull/440)）— 在 0.4 之前的安装下使用旧版 `data/` 前缀存储的生成，在存储根目录移动后现在能正确解析，修复了历史音频的 404 错误。

### 模型迁移
- 缓存为空时，迁移对话框不再挂起（[#439](https://github.com/jamiepine/voicebox/pull/439)）— 即使没有移动任何模型，后端现在也会发出完成 SSE 事件。
- 存储更改流程在无需迁移时会显示一个 toast 通知（[#433](https://github.com/jamiepine/voicebox/pull/433)），而不是执行无操作移动并重启服务器。
- 删除语音配置文件中的所有生成，现在也会删除关联的版本文件和数据库行（[#447](https://github.com/jamiepine/voicebox/pull/447)）— 之前孤立的版本会在存储中累积。

### 平台
- **Linux 系统音频捕获**（[#457](https://github.com/jamiepine/voicebox/pull/457)）— `cpal` 的 ALSA 后端不按名称公开 PulseAudio/PipeWire 监控源，因此之前的设备名称搜索从未匹配，并静默地回退到麦克风。检测现在使用 `pactl get-default-sink` + `pactl list short sources` 并通过 `PULSE_SOURCE` 路由，当 `pactl` 不存在时，保留基于名称的搜索作为回退。

### 前端 CI
- 首次 PR 时质量门禁（[#418](https://github.com/jamiepine/voicebox/pull/418)）— 新的 `.github/workflows/ci.yml` 在每个 PR 上运行 `bun run typecheck` + `bun run build:web`。修复了之前存在的、被 `@ts-expect-error` 抑制的类型问题，清理了 `useAutoUpdater` 中的依赖数组拼写错误（`[platform.metadata.isTauricheckOnMountcheckForUpdates]`），并从 `ModelManagement.tsx` 中移除了 100 多行死代码 `ModelItem`。
- 后续：将 `apiClient.migrateModels()` 的返回类型扩展为包含 `moved` 和 `errors`，以便存储更改处理程序能针对真实后端响应进行类型检查（[#470](https://github.com/jamiepine/voicebox/pull/470)）。

### 文档
- 在快速入门和 README 中澄清，副语言标签（`[laugh]`、`[sigh]`）仅适用于 Chatterbox Turbo；其他引擎将其视为字面文本（[#450](https://github.com/jamiepine/voicebox/pull/450)）。

### 新贡献者
- [@Bortlesboat](https://github.com/Bortlesboat) — 生成取消（#444）
- [@gaojulong](https://github.com/gaojulong) — 迁移对话框挂起修复（#439）
- [@fuleinist](https://github.com/fuleinist) — 迁移无操作 toast（#433）
- [@erionjuniordeandrade-a11y](https://github.com/erionjuniordeandrade-a11y) — 前端 CI + 类型强化（#418）
- [@estefrac](https://github.com/estefrac) — Linux pactl 系统音频捕获（#457）

## [0.4.0] - 2026-04-16

迄今为止最大的 Voicebox 版本。三个新的 TTS 引擎将产品线扩展到**七个** — HumeAI TADA、Kokoro 82M 和 Qwen CustomVoice 加入了 Qwen3-TTS、LuxTTS、Chatterbox Multilingual 和 Chatterbox Turbo 的行列。GPU 支持扩展到 Intel Arc（XPU）和 NVIDIA Blackwell（RTX 50 系列），并带有运行时诊断功能，可在您的 PyTorch 构建与 GPU 不匹配时发出警告。CUDA 后端现在拆分为独立版本化的服务器和库归档文件，因此升级不再需要重新下载 4 GB 的 PyTorch/CUDA DLL。

此版本也标志着一个重要的社区时刻：**13 位新贡献者**在 0.4.0 中提供了修复和功能。三十多个错误修复针对的是跟踪器中最常报告的问题 — numpy 2.x TTS 崩溃、Windows 后台服务器可靠性、macOS 11 启动失败、音频播放静音、故事剪辑拆分竞争、历史记录状态过时等等。

### 新的 TTS 引擎

#### HumeAI TADA — 富有表现力的英语和多语言（[#296](https://github.com/jamiepine/voicebox/pull/296)）
- 添加了 `tada-1b`（英语）和 `tada-3b-ml`（多语言）后端
- 用轻量级 DAC 垫片替换了 `descript-audio-codec` 以减少依赖
- 将音频解码切换到 `soundfile` 以规避 `torchcodec` 打包问题
- 将受门控的 Llama 分词器查找重定向到无门控镜像，以便模型加载开箱即用
- 修复了损坏其他引擎 `AutoTokenizer` 的分词器补丁
- 修复了冻结构建中的 TorchScript 错误

#### Kokoro 82M — 快速轻量级 TTS（[#325](https://github.com/jamiepine/voicebox/pull/325)）
- 添加了 Kokoro 82M 引擎，并引入了新的语音配置文件类型系统，用于区分预设声音和克隆配置文件
- 配置文件网格现在直接处理引擎兼容性 — 移除了冗余的下拉菜单过滤
- 收紧了 Kokoro 配置文件处理，使得预设声音不能像克隆配置文件那样被编辑

#### Qwen CustomVoice（[#328](https://github.com/jamiepine/voicebox/pull/328)）
- 添加了由 Qwen3-TTS 支持的 `qwen-custom-voice` 预设引擎
- 在整个生成流程中强制预设/配置文件引擎兼容性
- 浮动生成器现在显示所有引擎，而不是静默过滤

### 语音配置文件 UX

直到 0.4 版本，Voicebox 中的每个引擎都是克隆模型，因此每个语音配置文件都可以与每个引擎一起使用，配置文件网格只是全部显示它们。引入 Kokoro 和 Qwen CustomVoice（它们基于预设声音而非克隆样本工作）首次打破了这一假设。`main` 分支上的早期版本通过所选引擎过滤网格，这导致运行预发布版本的用户认为，只要他们切换到仅预设引擎，他们克隆的声音就消失了。

此版本在问题到达标记版本之前就提供了解决方案：

- **灰显而非过滤** — 所有配置文件始终可见；不受支持的配置文件以暗淡方式渲染，并在网格底部显示兼容性提示
- **选择时自动切换** — 点击灰显的配置文件会选中它，并将引擎切换为兼容的引擎，而不是静默地什么都不做
- **为 Qwen CustomVoice 恢复指令切换** — 当选择 CustomVoice 时，浮动生成框现在会显示一个交付指令输入（语气、情感、节奏）。在新的多引擎阵容稳定期间，该功能被全面隐藏，因为大多数引擎不尊重该 kwarg；现在仅针对实际为基于指令的风格控制而训练的那个引擎有条件地暴露
- 受支持的配置文件排序在前；网格在引擎/排序更改后将选中的配置文件滚动到视图中
- 修复了选项卡导航时的引擎不同步 — 表单现在从存储中初始化其引擎
- 通过弹跳选择以重新触发自动切换，修复了禁用且选中的卡片点击边缘情况
- 清理了滚动效果计时器（requestAnimationFrame + setTimeout），以防止在卸载或快速选择更改时出现过时的 DOM 写入

### GPU 和平台

#### Intel Arc（XPU）支持（[#320](https://github.com/jamiepine/voicebox/pull/320)）
- 所有基于 PyTorch 的后端均提供一流的 Intel Arc 支持
- 设备感知的种子生成、GPU 状态面板中的 XPU 检测以及设置流程检测
- 在设置中报告正确的设备名称和 VRAM

#### Blackwell / RTX 50 系列支持（[#316](https://github.com/jamiepine/voicebox/pull/316)，[#401](https://github.com/jamiepine/voicebox/pull/401)）
- 将 CUDA 后端从 cu126 升级到 cu128 以支持 RTX 50 系列
- 通过 `TORCH_CUDA_ARCH_LIST` 向 CUDA 构建添加了 `sm_120+PTX`，以实现与 Blackwell 架构的前向兼容性（关闭了 5 个未解决的报告：#386、#395、#396、#399、#400）
- GPU 设置 UI 围绕安装/卸载状态进行了修复

#### GPU 兼容性诊断（[#367](https://github.com/jamiepine/voicebox/pull/367)，改编）
- 新的 `check_cuda_compatibility()` 函数比较当前设备的计算能力与捆绑的 PyTorch 的架构列表
- 健康端点公开一个 `gpu_compatibility_warning` 字段，以便 UI 可以显示不匹配
- 当安装的 PyTorch 构建不支持检测到的 GPU 时，启动日志会记录 `WARN`
- GPU 状态标签显示 `[UNSUPPORTED - see logs]` — 不再有静默的“无内核映像”失败

#### 拆分 CUDA 后端（[#298](https://github.com/jamiepine/voicebox/pull/298)）
- CUDA 后端现在作为两个独立版本化的归档文件提供：一个小的服务器二进制文件和一个大的库归档文件（约 4 GB 的 PyTorch/CUDA DLL）
- 升级 Voicebox 时，如果只有服务器二进制文件更改，则不再重新下载库归档文件
- 在 `download_cuda_binary()` 周围添加了 `asyncio.Lock`，以便自动更新和手动下载不会竞争同一个临时文件（[#428](https://github.com/jamiepine/voicebox/pull/428)）
- 更新了 `package_cuda.py` 以适配 PyInstaller 6.18 onedir 布局
- 即使在提取过程中安装中止，临时归档文件也始终在失败时被清理

### 错误修复

#### 关键：TTS 生成
- **numpy 2.x `torch.from_numpy` 崩溃**（[#361](https://github.com/jamiepine/voicebox/pull/361)）— 针对 numpy 1.x ABI 编译的 torch 在与 numpy 2.x 配对时静默失败，导致捆绑的 macOS Intel / Rosetta 构建中的每个 TTS 请求都出现 `RuntimeError: Numpy is not available` / `Unable to create tensor`。在 requirements 中锁定了 `numpy<2.0`，并添加了一个带有 `ctypes.memmove` 回退的 PyInstaller 运行时钩子作为双重保险。之后进行了强化，在遇到未知数据类型时引发错误，而不是静默地将字节重新解释为 float32。

#### 平台可靠性
- **Windows 后台服务器**（[#402](https://github.com/jamiepine/voicebox/pull/402)）— “关闭后保持服务器运行”现在真正保持服务器运行。HTTP `/watchdog/disable` 请求可能在 Windows 上输给进程退出的竞争；添加了一个 `.keep-running` 哨兵文件作为同步回退，并在启动时清理过时的哨兵，以避免孤立的服务器进程
- **macOS 11 启动崩溃**（[#424](https://github.com/jamiepine/voicebox/pull/424)）— 弱链接了 ScreenCaptureKit，以便应用可以在 macOS < 12.3 上启动，而不是在 dyld 解析时崩溃。将系统音频捕获置于真实的 `sw_vers` 版本检查之后，以便不受支持的系统干净地显示“不可用”，而不是在运行时崩溃
- **macOS Intel（x86_64）设置**（[#416](https://github.com/jamiepine/voicebox/pull/416)）— 将 `torch>=2.7.0` 放宽为 `torch>=2.2.0`。PyTorch 在 2.2.2 之后放弃了预构建的 x86_64 wheel，因此 Intel Mac 开发者无法再 `pip install`。现在根据平台解析为最新的兼容 torch 版本
- **离线模型加载**（[#318](https://github.com/jamiepine/voicebox/pull/318)）— Qwen TTS 和 Whisper 在加载缓存模型时强制启用离线模式，因此启动无需网络访问
- **使用外部服务器的 GUI 启动**（[#319](https://github.com/jamiepine/voicebox/pull/319)）— 修复了指向远程/外部服务器时的 GUI 启动，并添加了服务器切换时的数据刷新；强化了健康验证和错误处理
- **Windows 上的 Qwen3-TTS 缓存拆分**（改编自 [#218](https://github.com/jamiepine/voicebox/pull/218)）— 将 `Qwen3TTSModel.from_pretrained` 路由到 `hf_constants.HF_HUB_CACHE`，以便语音分词器和 `preprocessor_config.json` 从单个缓存根目录解析
- **Qwen3-TTS 打包**（[#305](https://github.com/jamiepine/voicebox/pull/305)）— 在 PyInstaller 构建中打包 `qwen_tts` 源文件，以修复冻结构建中的 `inspect.getsource` 错误
- **后端导入路径**（[#345](https://github.com/jamiepine/voicebox/pull/345)）— 将惰性导入移至顶层并使用绝对路径，以解决由生产构建中的 `ModuleNotFoundError` 引起的“保存预设失败”错误
- **效果服务导入**（[#384](https://github.com/jamiepine/voicebox/pull/384)）— 通过切换到相对导入修复了预设创建/更新时的 `ModuleNotFoundError`（#349）

#### 音频和播放
- **cpal 流静默播放**（[#405](https://github.com/jamiepine/voicebox/pull/405)）— `cpal::Stream` 在 `play()` 之后立即在函数返回时被丢弃，导致每次播放都变为静音。现在保持流直到缓冲区耗尽或停止标志触发（#404）

#### 故事和历史记录
- **剪辑拆分竞争**（[#403](https://github.com/jamiepine/voicebox/pull/403)）— 快速双击拆分可能以不一致的状态竞争进入 `split_story_item`。在后端添加了 `with_for_update()` 行锁定，在前端添加了 `isPending` 保护（#366）
- **历史记录 `status` 过时**（[#394](https://github.com/jamiepine/voicebox/pull/394)）— `GET /history/{id}` 硬编码了 `status="completed"`，忽略了数据库行，破坏了任何轮询作业完成的客户端。现在从实际行返回 `status`、`error`、`engine`、`model_size` 和 `is_favorited`
- **“清除失败的”批量按钮**（[#412](https://github.com/jamiepine/voicebox/pull/412)）— 新的 `DELETE /history/failed` 端点和一个显示 `"N failed generations"` 并带有清除按钮的标题条，补充了 #321 中添加的每行垃圾桶图标（#410）
- **删除失败的生成**（[#321](https://github.com/jamiepine/voicebox/pull/321)）— 在重试按钮旁边添加了一个垃圾桶图标，以便可以清理失败的条目，而无需先重试

#### 安全与保障
- **语音提示缓存强化**（[#429](https://github.com/jamiepine/voicebox/pull/429)）— 根据 PyTorch 2.6 建议，对缓存的语音提示使用 `torch.load(weights_only=True)`；用 `Path.is_relative_to()` 替换了基于字符串的 SPA 路径保护，以实现更健壮的路径遍历保护

#### 基础设施和 Docker
- **Docker Web 构建**（[#344](https://github.com/jamiepine/voicebox/pull/344)）— 在 Docker Web 构建中包含 `CHANGELOG.md`，以便应用内更新日志页面在 Docker 部署中工作
- **Docker numba 缓存**（[#425](https://github.com/jamiepine/voicebox/pull/425)）— 在 docker-compose 中设置 `NUMBA_CACHE_DIR`，以便 numba 可以在容器运行时写入其 JIT 缓存（#308）
- **相对媒体路径**（[#332](https://github.com/jamiepine/voicebox/pull/332)）— 媒体路径现在相对于配置的数据目录存储，而不是相对于 CWD 解析，因此数据目录可以在安装之间移植

### 开发者工具

- 新的 `triage-prs` agent 技能 — 编码了端到端的 PR 快速运行工作流（分类 → 分类文档 → 变基 → 压缩合并 → 后续），以便未来的发布周期可以重现它
- 使用添加 TADA 和 Kokoro 学到的模式重写了 TTS 引擎指南
- 添加了 API 重构计划和 CUDA 库附加组件设计文档
- 修复了入门部分中的损坏链接（[#332](https://github.com/jamiepine/voicebox/pull/332)）

### 新贡献者

衷心感谢所有在此版本中向 Voicebox 贡献首个 PR 的人：

[@liorshahverdi](https://github.com/liorshahverdi)、[@nicoschtein](https://github.com/nicoschtein)、[@ArfianID](https://github.com/ArfianID)、[@aimaaaimaa](https://github.com/aimaaaimaa)、[@maxmcoding](https://github.com/maxmcoding)、[@Khalodddd](https://github.com/Khalodddd)、[@LuisSambrano](https://github.com/LuisSambrano)、[@shaun0927](https://github.com/shaun0927)、[@malletfils](https://github.com/malletfils)、[@mvanhorn](https://github.com/mvanhorn)、[@kuishou68](https://github.com/kuishou68)、[@txhno](https://github.com/txhno)、[@MukundaKatta](https://github.com/MukundaKatta)

## [0.3.0] - 2026-03-17

此版本将后端重写为模块化架构，将设置 UI 彻底改造为路由子页面，修复了音频播放器冻结问题，将文档迁移到 Fumadocs，并发布了一批针对跟踪器中最常报告问题的错误修复。

后端的 3000 行单体 `main.py` 已被分解为领域路由器、服务层和适当的数据库包。样式指南和 ruff 配置现在强制执行一致性。在前端，设置已被拆分为专用的路由页面，包括服务器日志、更新日志查看器和关于页面。音频播放器不再在播放过程中冻结，模型加载状态现在在 UI 中可见。修复了七个用户报告的错误，包括样本上传期间的服务器崩溃、生成列表过时、晦涩的错误消息以及 RTX 50 系列 GPU 的 CUDA 支持。

### 设置彻底改造（[#294](https://github.com/jamiepine/voicebox/pull/294)）
- 将设置拆分为路由子标签：通用、生成、GPU、日志、更新日志、关于
- 添加了带有自动滚动的实时服务器日志查看器
- 添加了在构建时解析 `CHANGELOG.md` 的应用内更新日志页面
- 添加了关于页面，包含版本信息、许可证和生成文件夹快速打开
- 提取了可重用的 `SettingRow` 组件，以实现一致的设置布局

### 音频播放器修复（[#293](https://github.com/jamiepine/voicebox/pull/293)）
- 修复了音频播放器在播放过程中冻结的问题
- 通过更好的状态管理和监听器清理改进了播放 UX
- 修复了重新生成期间的重启竞争条件
- 为音频元素重新渲染添加了稳定的键
- 改进了播放器控件的可访问性

### 后端重构（[#285](https://github.com/jamiepine/voicebox/pull/285)）
- 将所有路由从 `main.py` 提取到 `backend/routes/` 下的 13 个领域路由器中 — `main.py` 从约 3100 行减少到约 10 行
- 将 CRUD 和服务模块移动到 `backend/services/`，平台检测移动到 `backend/utils/`
- 将单体 `database.py` 拆分为 `database/` 包，包含独立的 `models`、`session`、`migrations` 和 `seed` 模块
- 添加了 `backend/STYLE_GUIDE.md` 和带有 ruff 代码检查配置的 `pyproject.toml`
- 移除了死代码：未使用的 `_get_cuda_dll_excludes`、过时的 `studio.py`、`example_usage.py`、旧的 `Makefile`
- 将跨 TTS 后端的共享逻辑去重到 `backends/base.py`
- 改进了启动日志记录，包含版本、平台、数据目录和数据库统计信息
- 修复了启动数据库会话泄漏 — 会话现在在 `finally` 块中回滚和关闭
- 隔离了关闭卸载调用，以便一个后端故障不会阻塞其他后端
- 处理了 `story_items` 迁移中的空持续时间
- 当目标是源缓存的子目录时，拒绝模型迁移

### 文档重写（[#288](https://github.com/jamiepine/voicebox/pull/288)）
- 将文档站点从 Mintlify 迁移到 Fumadocs（基于 Next.js）
- 使用 README 中的内容重写了介绍和根页面
- 在所有页面上添加了“在 GitHub 上编辑”链接和最后更新时间戳
- 生成了 OpenAPI 规范并自动生成了 API 参考页面
- 移除了过时的规划文档（`CUDA_BACKEND_SWAP`、`EXTERNAL_PROVIDERS`、`MLX_AUDIO`、`TTS_PROVIDER_ARCHITECTURE` 等）
- 侧边栏组现在默认展开；根目录重定向到 `/docs`
- 添加了 OG 图像元数据和 `/og` 预览页面

### UI 和前端
- 添加了模型加载状态指示器和效果预设下拉菜单（[3187344](https://github.com/jamiepine/voicebox/commit/3187344)）
- 修复了重新生成期间的标签竞争条件
- 为选择组件添加了可访问的焦点样式
- 柔化了选择焦点指示器的不透明度
- 解决了 CodeRabbit 审查中的 4 个关键问题和 12 个主要问题

### 错误修复（[#295](https://github.com/jamiepine/voicebox/pull/295)）
- 修复了样本上传导致服务器崩溃的问题 — 音频解码现在在线程池中运行，而不是阻塞异步事件循环（[#278](https://github.com/jamiepine/voicebox/issues/278)）
- 修复了生成完成时生成列表不更新的问题 — 切换到 `refetchQueries` 以实现可靠的缓存失效，添加了 SSE 错误回退，并在完成时重置页面（[#231](https://github.com/jamiepine/voicebox/issues/231)）
- 修复了错误 toast 显示 `[object Object]` 而不是实际错误消息的问题（[#290](https://github.com/jamiepine/voicebox/issues/290)）
- 为 `/transcribe` 端点添加了 Whisper 模型选择（`base`、`small`、`medium`、`large`、`turbo`）并扩展了语言支持（[#233](https://github.com/jamiepine/voicebox/issues/233)）
- 将 CUDA 后端构建从 cu121 升级到 cu126，以支持 RTX 50 系列（Blackwell）GPU（[#289](https://github.com/jamiepine/voicebox/issues/289)）
- 处理了 SSE 和流式端点中的客户端断开连接，以抑制 `[Errno 32] Broken Pipe` 错误（[#248](https://github.com/jamiepine/voicebox/issues/248)）
- 修复了由于 Qwen3-TTS 依赖项上的 pip 哈希不匹配导致的 Docker 构建失败（[#286](https://github.com/jamiepine/voicebox/issues/286)）
- 添加了 50 MB 上传大小限制，并采用分块读取以防止样本上传时出现无界内存分配
- 消除了样本处理管道中冗余的双重音频解码

### 平台修复
- 用 `TcpStream` + PowerShell 替换了 Windows 端口检测中的 `netstat`（[#277](https://github.com/jamiepine/voicebox/pull/277)）
- 修复了 Docker 前端构建并清理了 Docker 文档
- 修复了 macOS 下载链接以使用 `.dmg` 而不是 `.app.tar.gz`
- 向着陆站点添加了动态下载重定向路由

### 发布工具
- 添加了 `draft-release-notes` 和 `release-bump` agent 技能
- 连接了 CI 发布工作流，以从 `CHANGELOG.md` 中提取发布说明用于 GitHub Releases
- 用所有历史版本回填了更新日志

## [0.2.3] - 2026-03-15

“开发环境能用，生产环境不行”版本。此版本修复了一系列 PyInstaller 打包问题，这些问题阻止了模型下载、加载、生成和进度跟踪在生产构建中工作。

### 模型下载现在真正有效

v0.2.1/v0.2.2 构建无法下载或加载开发安装中尚未缓存的模型。此版本修复了整个链条：

- **Chatterbox、Chatterbox Turbo 和 LuxTTS** 都能在捆绑构建中正确下载、加载和生成
- **实时下载进度** — 字节级进度条现在在生产环境中工作。根本原因：`huggingface_hub` 根据记录器级别静默禁用 tqdm 进度条，这阻止了我们的进度跟踪器接收字节更新。我们现在强制启用内部计数器，无论日志级别如何。
- **修复了 Python 3.12.0 `code.replace()` 错误** — macOS 构建使用的是 Python 3.12.0，它有一个[已知的 CPython 错误](https://github.com/pyinstaller/pyinstaller/issues/7992)，当 PyInstaller 重写代码对象时会损坏字节码。这导致在 scipy/torch 导入期间出现 `NameError: name 'obj' is not defined` 崩溃。已升级到 Python 3.12.13。

### PyInstaller 修复

- 收集所有 `inflect` 文件 — `typeguard` 的 `@typechecked` 装饰器在导入时调用 `inspect.getsource()`，这需要 `.py` 源文件，而不仅仅是字节码。修复了 LuxTTS “无法获取源代码”错误。
- 收集所有 `perth` 文件 — 捆绑了 Chatterbox 在运行时需要的预训练水印模型（`hparams.yaml`、`.pth.tar`）
- 收集所有 `piper_phonemize` 文件 — 捆绑了 LuxTTS 进行文本到音素转换所需的 `espeak-ng-data/`（音素表、语言词典）
- 在冻结构建中设置 `ESPEAK_DATA_PATH`，以便 espeak-ng C 库找到捆绑的数据，而不是查看 `/usr/share/espeak-ng-data/`
- 收集所有 `linacodec` 文件 — 修复了 Vocos 编解码器中的 `inspect.getsource` 错误
- 收集所有 `zipvoice` 文件 — 修复了 LuxTTS 语音克隆中的源代码查找
- 复制 `requests`、`transformers`、`huggingface-hub`、`tokenizers`、`safetensors`、`tqdm` 的元数据 — 修复了冻结二进制文件中的 `importlib.metadata` 查找
- 为 `chatterbox`、`chatterbox_turbo`、`luxtts`、`zipvoice` 后端添加了隐藏导入
- 添加了 `multiprocessing.freeze_support()` 以修复冻结二进制文件中的 resource_tracker 子进程崩溃
- `--noconsole` 现在仅适用于 Windows — macOS/Linux 需要 stdout/stderr 用于 Tauri 侧车程序日志捕获
- 强化了 `sys.stdout`/`sys.stderr` devnull 重定向，以测试可写性，而不仅仅是 `None` 检查

### 更新程序

- 修复了使用 `v1Compatible` 为 `tauri-action` 签名文件生成更新程序工件的问题
- 将 `tauri-action` 更新到 v0.6 以修复更新程序 JSON 和 `.sig` 生成

### 其他修复

- 所有后端模型加载错误现在都记录完整回溯（之前只是 `str(e)`）

## [0.2.2] - 2026-03-15

- 修复了捆绑构建中的 Chatterbox 模型支持
- 修复了捆绑构建中的 LuxTTS/ZipVoice 支持
- 当应用版本更改时自动更新 CUDA 二进制文件
- CUDA 下载进度条
- 修复了 macOS 上服务器进程保持活动的问题（SIGHUP 处理、看门狗宽限期）
- 在 Windows 上运行 CUDA 二进制文件时隐藏控制台窗口

## [0.2.1] - 2026-03-15

Voicebox v0.1.x 是一个围绕 Qwen3-TTS 构建的单引擎语音克隆应用。v0.2.0 是一次从头开始的重新思考：四个 TTS 引擎、23 种语言、副语言情感控制、后处理效果管道、无限生成长度、异步生成队列，以及对每个主要 GPU 供应商的支持。还有 Docker。

### 新的 TTS 引擎

#### 多引擎架构

Voicebox 现在在线程安全的每引擎后端注册表后面运行**四个独立的 TTS 引擎**。通过单个下拉菜单按生成切换引擎 — 无需重启。

| 引擎                          | 语言     | 大小    | 主要优势                                     |
| --------------------------- | -------- | ------- | -------------------------------------------- |
| **Qwen3-TTS 1.7B**          | 10       | ~3.5 GB | 最高质量，交付指令                             |
| **Qwen3-TTS 0.6B**          | 10       | ~1.2 GB | 更轻量、更快的变体                             |
| **LuxTTS**                  | 英语     | ~300 MB | CPU 友好，48 kHz 输出，150 倍实时速度          |
| **Chatterbox Multilingual** | 23       | ~3.2 GB | 最广泛的语言覆盖，零样本克隆                   |
| **Chatterbox Turbo**        | 英语     | ~1.5 GB | 350M 参数，低延迟，副语言标签                  |

#### Chatterbox Multilingual — 23 种语言（[#257](https://github.com/jamiepine/voicebox/pull/257)）

支持阿拉伯语、中文、丹麦语、荷兰语、英语、芬兰语、法语、德语、希腊语、希伯来语、印地语、意大利语、日语、韩语、马来语、挪威语、波兰语、葡萄牙语、俄语、西班牙语、斯瓦希里语、瑞典语和土耳其语的零样本语音克隆。

#### LuxTTS — 轻量级英语 TTS（[#254](https://github.com/jamiepine/voicebox/pull/254)）

一个快速、CPU 友好的英语引擎。约 300 MB 下载，48 kHz 输出，在 CPU 上以 150 倍实时速度运行。

#### Chatterbox Turbo — 富有表现力的英语（[#258](https://github.com/jamiepine/voicebox/pull/258)）

一个快速的 350M 参数英语模型，带有内联副语言标签。

#### 副语言标签自动完成（[#265](https://github.com/jamiepine/voicebox/pull/265)）

在文本输入中键入 `/` 并选择 Chatterbox Turbo，即可打开**9 个表现力标签**的自动完成：`[laugh]` `[chuckle]` `[gasp]` `[cough]` `[sigh]` `[groan]` `[sniff]` `[shush]` `[clear throat]`

### 生成

#### 无限生成长度 — 自动分块（[#266](https://github.com/jamiepine/voicebox/pull/266)）

长文本现在自动在句子边界处拆分，按块生成，然后交叉淡入淡出拼接在一起。引擎无关。

- 自动分块限制滑块 — 100–5,000 个字符（默认 800）
- 交叉淡入淡出滑块 — 0–200ms（默认 50ms）
- 最大文本长度提高到 50,000 个字符
- 智能拆分尊重缩写、CJK 标点和 `[tags]`

#### 异步生成队列（[#269](https://github.com/jamiepine/voicebox/pull/269)）

生成现在完全非阻塞。串行执行队列防止 GPU 争用。实时 SSE 状态流式传输。

#### 生成版本

每个生成现在支持多个版本，并带有来源跟踪 — 原始版本、效果版本、录制版本、来源跟踪、故事中的版本固定以及收藏夹。

### 后处理效果（[#271](https://github.com/jamiepine/voicebox/pull/271)）

由 Spotify 的 `pedalboard` 库驱动的完整音频效果系统：音高偏移、混响、延迟、合唱/镶边、压缩器、增益、高通滤波器、低通滤波器。4 个内置预设、自定义预设、每个配置文件的默认效果和实时预览。

### 平台支持

- **Windows 支持**（[#272](https://github.com/jamiepine/voicebox/pull/272)）— 完整的 Windows 支持，带有 CUDA GPU 检测
- **Linux**（[#262](https://github.com/jamiepine/voicebox/pull/262)）— AMD ROCm、NVIDIA GBM 修复、WebKitGTK 麦克风访问（从源代码构建）
- **NVIDIA CUDA 后端交换**（[#252](https://github.com/jamiepine/voicebox/pull/252)）— 从应用内下载并交换 CUDA 后端
- **Intel Arc（XPU）和 DirectML** — PyTorch 后端支持 Intel Arc 和 DirectML
- **Docker + Web 部署**（[#161](https://github.com/jamiepine/voicebox/pull/161)）— 3 阶段构建、非 root 运行时、健康检查
- **Whisper Turbo** — 添加了 `openai/whisper-large-v3-turbo` 作为转录模型选项

### 模型管理（[#268](https://github.com/jamiepine/voicebox/pull/268)）

按模型卸载、自定义模型目录、模型文件夹迁移、下载取消/清除 UI（[#238](https://github.com/jamiepine/voicebox/pull/238)）、重构的设置 UI。

### 安全性和可靠性

- CORS 强化（[#88](https://github.com/jamiepine/voicebox/pull/88)）
- 网络访问切换（[#133](https://github.com/jamiepine/voicebox/pull/133)）
- 离线崩溃修复（[#152](https://github.com/jamiepine/voicebox/pull/152)）
- 原子音频保存（[#263](https://github.com/jamiepine/voicebox/pull/263)）
- 文件系统健康端点
- Chatterbox float64 数据类型修复（[#264](https://github.com/jamiepine/voicebox/pull/264)）

### 可访问性（[#243](https://github.com/jamiepine/voicebox/pull/243)）

屏幕阅读器支持、键盘导航、所有交互控件上具有状态感知的 `aria-label` 属性。

### UI 打磨

- 重新设计的着陆页（[#274](https://github.com/jamiepine/voicebox/pull/274)）
- 声音选项卡彻底改造，带有内联检查器
- 响应式布局改进
- 重复配置文件名称验证（[#175](https://github.com/jamiepine/voicebox/pull/175)）

### 社区贡献者

[@haosenwang1018](https://github.com/haosenwang1018)、[@Balneario-de-Cofrentes](https://github.com/Balneario-de-Cofrentes)、[@ageofalgo](https://github.com/ageofalgo)、[@mikeswann](https://github.com/mikeswann)、[@rayl15](https://github.com/rayl15)、[@mpecanha](https://github.com/mpecanha)、[@ways2read](https://github.com/ways2read)、[@ieguiguren](https://github.com/ieguiguren)、[@Vaibhavee89](https://github.com/Vaibhavee89)、[@pandego](https://github.com/pandego)、[@luminest-llc](https://github.com/luminest-llc)

## [0.1.13] - 2026-02-23

### 稳定性和可靠性

- [#95](https://github.com/jamiepine/voicebox/pull/95) 修复：选择 0.6B 模型仍会下载并使用 1.7B
- [#93](https://github.com/jamiepine/voicebox/pull/93) fix(mlx)：为 Apple Silicon 捆绑原生库并放宽错误处理
- [#79](https://github.com/jamiepine/voicebox/pull/79) 修复：处理 Content-Disposition 头中的非 ASCII 文件名
- [#78](https://github.com/jamiepine/voicebox/pull/78) 修复：在非安全上下文中保护 getUserMedia 调用免受未定义 mediaDevices 的影响
- [#77](https://github.com/jamiepine/voicebox/pull/77) 修复：在删除声音和通道前等待确认
- [#128](https://github.com/jamiepine/voicebox/pull/128) 修复：解决多个问题（#96、#119、#111、#108、#121、#125、#127）
- [#40](https://github.com/jamiepine/voicebox/pull/40) 修复：音频导出路径解析

### 构建和打包

- [#122](https://github.com/jamiepine/voicebox/pull/122) fix(web)：向 web 配置添加 @tailwindcss/vite 插件
- [#126](https://github.com/jamiepine/voicebox/pull/126) 创建 requirements.txt

### UX 和文档

- [#44](https://github.com/jamiepine/voicebox/pull/44) 增强浮动生成框 UX
- [#57](https://github.com/jamiepine/voicebox/pull/57) chore：更新 README 中的仓库 URL
- [#146](https://github.com/jamiepine/voicebox/pull/146) 向着陆页添加 Spacebot 横幅
- [#1](https://github.com/jamiepine/voicebox/pull/1) 改进

## [0.1.12] - 2026-01-31

### 模型下载 UX 彻底改造

- 实时下载进度跟踪，带有准确的百分比和速度信息
- 即使没有下载，生成期间也不再显示下载通知
- 整个下载过程中更好的错误处理和状态报告

### 其他改进

- 增强了健康检查端点，包含 GPU 类型信息
- 改进了模型缓存验证
- 更可靠的 SSE 进度更新
- 实际更新通知 — 不再需要手动在设置中检查

## [0.1.11] - 2026-01-30

- 修复了 MLX 上的转录
- 修复了模型下载进度（终于）

## [0.1.10] - 2026-01-30

### Apple Silicon 上更快的生成

巨大的速度提升，从每次生成约 20 秒降至 2-3 秒。为 Apple Silicon 添加了原生 MLX 后端支持，在 M 系列 macOS 机器上提供了显著更快的 TTS 和 STT 生成。

- **MLX 后端** — 使用 MLX 框架为 Apple Silicon 优化的新后端实现
- **动态后端选择** — 自动检测平台并在 MLX（macOS）和 PyTorch（其他平台）之间选择
- 将 TTS 和 STT 逻辑重构为模块化后端实现
- 更新了构建过程，为 macOS 构建包含 MLX 特定依赖项

## [0.1.9] - 2026-01-30

### 改进了语音配置文件创建流程

- 语音创建草稿：关闭模态框不再丢失工作
- 修复了 Whisper 仅转录英语或中文的问题，现在支持所有语言

### 改进了故事编辑器

- 添加了空格键用于播放/暂停
- 时间线现在在播放期间自动滚动以跟随播放头
- 修复了拾取时项目与鼠标的对齐问题
- 修复了选择项目的点击区域
- 修复了按下播放时播放头向前跳转的问题

### 生成框改进

- 指令模式不再清除提示文本
- 改进了 UI 整洁度

### 杂项

- 修复了模型已下载时生成期间显示“模型下载中”toast 的问题

## [0.1.8] - 2026-01-29

### 模型下载超时问题

修复了关键问题，即模型下载在 Windows 上会因“获取失败”错误而失败。重构了下载端点，使其立即返回并在后台继续下载。

### 跨平台缓存路径问题

修复了在 Windows 上不起作用的硬编码 `~/.cache/huggingface/hub` 路径。所有缓存路径现在使用 `hf_constants.HF_HUB_CACHE` 以实现正确的跨平台支持。

### Windows 进程管理

- 添加了 `/shutdown` 端点，用于在 Windows 上优雅关闭服务器
- 向健康检查响应添加了 `gpu_type` 字段

## [0.1.7] - 2026-01-29

- 在故事编辑器中修剪和拆分音频剪辑
- 故事编辑器中故事的自动激活，带有可见的播放头
- AudioPlayer 中的条件自动播放支持，以实现更好的用户控制
- 重构了 HistoryTable、SampleList 和生成表单中的音频加载
- 音频现在仅在明确意图时自动播放，防止意外播放

## [0.1.6] - 2026-01-29

### 引入故事

一个用于创作播客和生成对话的完整语音编辑器。

- **故事编辑器** — 使用基于时间线的编辑器创建多声音叙事、播客或对话
- 用不同的声音创作音轨
- 内联编辑和排列音频片段
- 构建包含多个参与者的生成对话
- **改进的语音生成 UI** — 自动调整大小的输入、默认声音选择、更好的布局
- **音轨编辑器集成** — 故事项目中的内联音轨编辑

## [0.1.5] - 2026-01-28

修复了录制时长限制在 0:29 时自动停止，而不是超过限制并出错，导致用户丢失录制内容的问题。

## [0.1.4] - 2026-01-28

- 音频通道管理系统
- AudioPlayer 组件中的原生音频播放处理
- 重构了 ConnectionForm 和 Checkbox 组件
- 改进了布局一致性和响应性
- 添加了安全区域常量以实现更好的响应式设计

## [0.1.3] - 2026-01-27

- 改进了生成文本框
- 可能修复了 Windows 自动更新重启整个计算机的问题

## [0.1.2] - 2026-01-27

### 音频捕获和格式转换

- 添加了音频格式转换工具
- 增强了 macOS 和 Windows 上的系统音频捕获
- 改进了音频录制钩子
- 为 macOS 添加了音频输入授权
- 添加了音频捕获测试

### 更新系统

- 增强了自动更新程序功能和更新状态显示

## [0.1.1] - 2026-01-27

### 平台支持

- **macOS 音频捕获** — 用于样本创建的原生音频捕获支持
- **Windows 音频捕获** — WASAPI 实现，改进了线程安全性
- **Linux 支持** — 由于运行器磁盘空间限制，暂时移除了构建

### 音频功能

- 所有组件中音频样本的播放/暂停
- 三个新的样本组件：录制、系统捕获、带拖放功能的上传
- 音频验证、错误处理和一致的清理

### 语音配置文件管理

- 配置文件导入，带有文件大小验证（100MB 限制）
- 增强的配置文件表单，带有新的音频样本组件
- 音频文件上传的拖放支持

### 服务器管理

- 默认 URL 从 `localhost:8000` 更改为 `127.0.0.1:17493`
- 服务器重用逻辑、“保持服务器运行”偏好、孤立进程处理

### 构建和发布

- 添加了 `.bumpversion.cfg` 用于自动化版本管理
- 增强了图标生成脚本，支持多尺寸 Windows 图标

### 错误修复

- 修复了无时区日期字符串的日期格式化
- 修复了 getLatestRelease 文件过滤
- 改进了 Windows 上的音频时长元数据

## [0.1.0] - 2026-01-27

Voicebox 的首个公开版本 — 一个由 Qwen3-TTS 支持的开源语音合成工作室。

### 使用 Qwen3-TTS 进行语音克隆

- 从 HuggingFace 自动下载模型
- 多种模型大小（1.7B 和 0.6B）
- 用于即时重新生成的语音提示缓存
- 英语和中文支持

### 语音配置文件管理

- 从音频文件创建配置文件，或直接在应用中录制
- 每个配置文件多个样本，以实现更高质量的克隆
- 导入/导出配置文件
- 通过 Whisper 自动转录

### 语音生成

- 带有配置文件选择的简单文本转语音
- 用于可