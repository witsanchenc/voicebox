# 为 Voicebox 做贡献

感谢您有兴趣为 Voicebox 做出贡献！本文档提供了贡献指南和说明。

## 行为准则

- 保持尊重和包容
- 欢迎新手并帮助他们学习
- 专注于建设性的反馈
- 尊重不同的观点和经验

## 开始上手

### 前提条件

- **[Bun](https://bun.sh)** - 快速的 JavaScript 运行时和包管理器
  ```bash
  curl -fsSL https://bun.sh/install | bash
  ```

- **[Python 3.11+](https://python.org)** - 用于后端开发
  ```bash
  python --version  # 应为 3.11 或更高版本
  ```

- **[Rust](https://rustup.rs)** - 用于 Tauri 桌面应用（由 Tauri CLI 自动安装）
  ```bash
  rustc --version  # 检查是否已安装
  ```
- **[Tauri 前提条件](https://v2.tauri.app/start/prerequisites)** - Tauri 特定的系统依赖项（因操作系统而异）。

- **Git** - 版本控制

### 开发环境设置

安装 [just](https://github.com/casey/just)（`brew install just`、`cargo install just` 或 `winget install Casey.Just`），然后：

```bash
git clone https://github.com/YOUR_USERNAME/voicebox.git
cd voicebox

just setup   # 创建 venv，安装 Python + JS 依赖
just dev     # 启动后端 + 桌面应用
```

`just setup` 自动处理所有事项，包括：
- 创建 Python 虚拟环境
- 安装 Python 依赖（如果在 Windows 上检测到 NVIDIA GPU，则安装 CUDA PyTorch）
- 在 Apple Silicon 上安装 MLX 依赖
- 安装 JavaScript 依赖

`just dev` 同时启动后端和桌面应用。如果后端已在运行（例如，从另一个终端通过 `just dev-backend` 启动），它会检测到并仅启动前端。

其他有用的命令：

```bash
just dev-web       # 后端 + Web 应用（无 Tauri/Rust 构建）
just dev-backend   # 仅后端
just dev-frontend  # 仅 Tauri 应用（后端必须正在运行）
just kill          # 停止所有开发进程
just clean-all     # 清除所有内容并重新开始
just --list        # 查看所有可用命令
```

> **注意：** 在开发模式下，应用连接到手动启动的 Python 服务器。
> 捆绑的服务器二进制文件仅在生产构建中使用。

#### Windows 注意事项

justfile 通过 PowerShell 在 Windows 上原生运行。无需 WSL 或 Git Bash。在带有 NVIDIA GPU 的 Windows 上，`just setup` 会自动安装支持 CUDA 的 PyTorch 以实现 GPU 加速。

### 模型下载

模型在首次使用时自动从 HuggingFace Hub 下载：
- **Whisper**（转录）：首次转录时自动下载
- **Qwen3-TTS**（语音克隆）：首次生成时自动下载（约 2-4GB）

首次使用会因模型下载而较慢，但后续运行将使用缓存的模型。

### 构建

**构建生产应用：**

```bash
just build        # 构建 CPU 服务器二进制文件 + Tauri 安装程序
```

在 Windows 上，为本地测试构建 CUDA 支持：

```bash
just build-local  # 构建 CPU + CUDA 服务器二进制文件 + Tauri 安装程序
```

这会构建 CPU sidecar（与应用捆绑）、CUDA 二进制文件（放置在 `%APPDATA%/com.voicebox.app/backends/` 中用于运行时 GPU 切换）以及可安装的 Tauri 应用。

在 `tauri/src-tauri/target/release/bundle/` 中创建特定平台的安装程序（`.dmg`、`.msi`、`.AppImage`）。

**单独的构建目标：**

```bash
just build-server       # 仅 CPU 服务器二进制文件
just build-server-cuda  # 仅 CUDA 服务器二进制文件（Windows）
just build-tauri        # 仅 Tauri 桌面应用
just build-web          # 仅 Web 应用
```

**使用本地 Qwen3-TTS 开发版本构建：**

如果您正在积极开发或修改 Qwen3-TTS 库，请设置 `QWEN_TTS_PATH` 环境变量指向您的本地克隆：

```bash
export QWEN_TTS_PATH=~/path/to/your/Qwen3-TTS
just build-server
```

这会使 PyInstaller 使用您本地的 qwen-tts 版本，而不是 pip 安装的包。

### 生成 OpenAPI 客户端

启动后端服务器后：
```bash
./scripts/generate-api.sh
```
这会下载 OpenAPI schema 并在 `app/src/lib/api/` 中生成 TypeScript 客户端

### 将资源转换为 Web 格式

要优化用于 Web 的图片和视频，请运行：
```bash
bun run convert:assets
```

此脚本：
- 将 PNG 转换为 WebP（更好的压缩，相同的质量）
- 将 MOV 转换为 WebM（VP9 编解码器，更小的文件大小）
- 处理 `landing/public/` 和 `docs/public/` 中的文件
- **成功转换后删除原始文件**

**要求：** 安装 `webp` 和 `ffmpeg`：
```bash
brew install webp ffmpeg
```

> **注意：** 在提交新图片或视频之前运行此命令，以保持仓库大小较小。

## 开发工作流程

### 1. 创建分支

```bash
git checkout -b feature/your-feature-name
# 或
git checkout -b fix/your-bug-fix
```

### 2. 进行更改

- 编写清晰、可读的代码
- 遵循现有代码风格
- 为复杂逻辑添加注释
- 根据需要更新文档

### 3. 测试更改

- 在应用中手动测试
- 确保后端 API 端点正常工作
- 检查 TypeScript/Python 错误
- 验证 UI 组件正确渲染

### 4. 提交更改

编写清晰、描述性的提交信息：

```bash
git commit -m "添加功能：语音配置文件导出"
git commit -m "修复：音频播放 30 秒后停止"
```

### 5. 推送并创建 Pull Request（拉取请求）

```bash
git push origin feature/your-feature-name
```

然后在 GitHub 上创建一个 Pull Request（拉取请求），包含：
- 清晰的更改描述
- 截图（针对 UI 更改）
- 引用相关问题

## 代码风格

### TypeScript/React

- 使用 TypeScript 严格模式
- 遵循 React 最佳实践
- 使用带有 hooks（钩子）的函数式组件
- 优先使用命名导出
- 使用 Biome 格式化（自动运行）

```typescript
// 良好
export function ProfileCard({ profile }: { profile: Profile }) {
  return <div>{profile.name}</div>;
}

// 避免
export const ProfileCard = (props) => { ... }
```

### Python

- 遵循 PEP 8 风格指南
- 使用类型提示
- 对 I/O 操作使用 async/await
- 使用 Black 格式化（如果已配置）

```python
# 良好
async def create_profile(name: str, language: str) -> Profile:
    """创建一个新的语音配置文件。"""
    ...

# 避免
def create_profile(name, language):
    ...
```

### Rust

- 遵循 Rust 惯例
- 使用有意义的变量名
- 显式处理错误
- 使用 `rustfmt` 格式化

## 项目结构

```
voicebox/
├── app/              # 共享的 React 前端
│   └── src/
│       ├── components/   # UI 组件
│       ├── lib/          # 工具和 API 客户端
│       └── hooks/        # React hooks（钩子）
├── backend/          # Python FastAPI 服务器
│   ├── main.py       # API 路由
│   ├── tts.py        # 语音合成
│   └── ...
├── tauri/            # 桌面应用包装器
│   └── src-tauri/    # Rust 后端
└── scripts/          # 构建脚本
```

## 可贡献的领域

### 🐛 Bug 修复

- 检查现有 issues 中待修复的 bug
- 彻底测试您的修复
- 如果可能，添加测试

### ✨ 新功能

- 在提出工作之前，检查 README.md 中的路线图和 [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) 中的工程状态——它列出了优先任务（第 1 层 → 第 3 层）、已知的架构瓶颈以及正在评估的候选 TTS 引擎（包括某些引擎被搁置的原因）
- 先在 issue 中讨论主要功能
- 保持功能聚焦且范围明确

### 📚 文档

- 提高 README 的清晰度
- 添加代码注释
- 编写 API 文档
- 创建教程或指南

### 🎨 UI/UX 改进

- 改进可访问性
- 增强视觉设计
- 优化性能
- 添加动画/过渡效果

### 🔧 基础设施

- 改进构建过程
- 添加 CI/CD 改进
- 优化打包大小
- 添加测试基础设施

## API 开发

添加新的 API 端点时：

1. **在 `backend/main.py` 中添加路由**
2. **在 `backend/models.py` 中创建 Pydantic 模型**
3. **在适当的模块中实现业务逻辑**
4. **更新 OpenAPI schema**（FastAPI 自动完成）
5. **重新生成 TypeScript 客户端：**
   ```bash
   bun run generate:api
   ```
6. **使用端点文档更新 `backend/README.md`**

## 测试

目前，测试主要是手动的。添加测试时：

- **后端**：使用 pytest 进行 Python 测试
- **前端**：使用 Vitest 进行 React 组件测试
- **端到端**：使用 Playwright 进行端到端测试（未来）

## Pull Request（拉取请求）流程

1. **如果需要，更新文档**
2. **确保代码遵循风格指南**
3. **彻底测试您的更改**
4. **使用您的更改更新 CHANGELOG.md**
5. **请求维护者审查**

### PR 检查清单

- [ ] 代码遵循风格指南
- [ ] 文档已更新
- [ ] 更改已测试
- [ ] 无破坏性更改（或已记录）
- [ ] CHANGELOG.md 已更新

## 发布流程

发布由维护者管理：

1. **使用 bumpversion 升级版本：**
   ```bash
   # 安装 bumpversion（如果尚未安装）
   pip install bumpversion
   
   # 升级补丁版本（0.1.0 -> 0.1.1）
   bumpversion patch
   
   # 或升级次版本（0.1.0 -> 0.2.0）
   bumpversion minor
   
   # 或升级主版本（0.1.0 -> 1.0.0）
   bumpversion major
   ```
   
   这会自动：
   - 更新所有文件中的版本号（`tauri.conf.json`、`Cargo.toml`、所有 `package.json` 文件、`backend/main.py`）
   - 创建一个包含版本升级的 git 提交
   - 创建一个 git 标签（例如，`v0.1.1`、`v0.2.0`）

2. **使用发布说明更新 CHANGELOG.md**

3. **推送提交和标签：**
   ```bash
   git push
   git push --tags
   ```

4. **推送标签时，GitHub Actions 自动构建和发布**

## 故障排除

请参阅 [docs/content/docs/overview/troubleshooting.mdx](docs/content/docs/overview/troubleshooting.mdx) 了解常见问题和解决方案。

**快速修复：**

- **后端无法启动：** 检查 Python 版本（3.11+），确保 venv 已激活，安装依赖
- **Tauri 构建失败：** 确保已安装 Rust，使用 `cd tauri/src-tauri && cargo clean` 清理构建
- **OpenAPI 客户端生成失败：** 确保后端正在运行，检查 `curl http://localhost:17493/openapi.json`

## 有问题？

- 为 bug 或功能请求打开 issue
- 检查现有的 issues 和讨论
- 审查代码库以理解模式
- 查看 [docs/content/docs/overview/troubleshooting.mdx](docs/content/docs/overview/troubleshooting.mdx) 了解常见问题

## 其他资源

- [README.md](README.md) - 项目概览
- [backend/README.md](backend/README.md) - API 文档
- [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) - 实时工程路线图：架构、已发布与进行中的工作、优先处理的开放 issues、正在评估的候选 TTS 引擎、架构瓶颈。当您发布重要功能、关闭或搁置模型集成、或发现新的瓶颈时，请保持此文档更新。
- [docs/AUTOUPDATER_QUICKSTART.md](docs/AUTOUPDATER_QUICKSTART.md) - 自动更新程序设置
- [SECURITY.md](SECURITY.md) - 安全策略
- [CHANGELOG.md](CHANGELOG.md) - 版本历史

## 许可协议

通过贡献，您同意您的贡献将根据 MIT 许可证进行许可。

---

感谢您为 Voicebox 做出贡献！🎉