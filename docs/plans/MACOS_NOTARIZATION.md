# macOS Notarization（公证）与 Gatekeeper（门卫）

**状态：** 诊断中 — Homebrew Cask CI 在 macOS 15 (Sequoia) 上拒绝 v0.4.5；修复待定  
**涉及范围：** `.github/workflows/release.yml`、Tauri 打包器配置、sidecar（辅助程序）签名  
**最后审查时间：** 2026-04-24

## 背景

Homebrew Cask PR [#260314](https://github.com/Homebrew/homebrew-cask/pull/260314) 添加了 `brew install --cask voicebox`。CI 在 macOS 14 和 macOS 26（arm + intel）上通过，但在 macOS 15（arm + intel）上失败。0.4.3 版本添加了 DMG 级别的 stapling（钉选）来解决此问题，但并未推动 CI 进展——0.4.5 仍然失败。一位维护者在一个全新的 Sequoia VM 上重现了该失败。

本文档是当前的诊断分析以及有序的修复计划。

## 失败检查的实际操作

失败的步骤是 `brew audit --cask --online --signing --new voicebox`，而不是 `brew install`。`brew install` 在 CI 中端到端成功（日志显示安装阶段后出现 `Uninstalling Cask voicebox`）。`--signing` 审计会：

1. 下载 cask 的 `url`
2. 挂载 DMG
3. 对内部的 `.app` 运行 `spctl --assess -t open --context context:primary-signature`

该策略测试 extracted bundle（包）上的首次启动 Gatekeeper（门卫）路径。它会读取 `.app` 自身的代码签名和公证票据——DMG 包装器不参与其中。0.4.3 中添加的 staple（钉选）覆盖了 DMG，因此对此审计没有影响。

## 为什么是 Sequoia 而不是 Sonoma

macOS 15 上的 `spctl -t open` 强制执行了 macOS 14 容忍的检查：

- 需要 hardened-runtime（强化运行时）签名的安全时间戳。无时间戳的签名在 macOS 14 上通过，在 macOS 15 上失败。
- 对嵌套 Mach-O 的深度验证。如果任何嵌入的 `.dylib` 或辅助二进制文件带有 ad-hoc（临时）签名（或具有不同 Team ID 的签名），macOS 15 会拒绝整个 bundle（包）；macOS 14 通常接受。
- 必须在每个嵌套的可执行文件上设置 hardened runtime（强化运行时），而不仅仅是顶层应用程序二进制文件。外部应用程序声明的授权不会传播。

本地开发机器通过 `spctl`，因为第一方开发者上下文和缓存的公证票据掩盖了这些失败。一个没有先前信任状态的全新 Sequoia VM 则不会。

## 问题可能出在哪里

Voicebox 提供了在 `tauri.conf.json` 中 `externalBin` 下声明的 PyInstaller sidecars（辅助程序）：

- **0.4.x：** 仅 `voicebox-server`（macOS 上单个 `--onefile` Mach-O）
- **0.5.0+：** `voicebox-server` 和 `voicebox-mcp`（`voicebox-mcp` 是 0.5.0 中的新内容）

Tauri 的打包器使用配置的身份对每个 `externalBin` 进行签名，但不会自动应用 `--options=runtime` 或 `--timestamp`，也不会将外部应用程序的授权合并到 sidecar（辅助程序）签名中。外部的 `Voicebox` 二进制文件已正确签名，带有 hardened runtime（强化运行时）+ `disable-library-validation`；sidecars（辅助程序）很可能没有。

可能性排序：

1. Sidecar（辅助程序）`voicebox-server` 的签名缺少 hardened runtime（强化运行时）或安全时间戳。
2. Sidecar（辅助程序）继承了身份，但在 tauri-action 的最终公证传递之前已签名，因此公证票据实际上并未覆盖它。
3. Sidecar（辅助程序）的 PyInstaller 存档中的某些内容在运行时解包为一个 `.dylib`，Gatekeeper（门卫）在评估期间会检查该文件。

0.5.0 的修复必须覆盖两个 sidecars（辅助程序）。

## 诊断命令

针对新下载的发布版 DMG（不是开发构建，并且来自从未打开过该应用程序的机器）运行：

```
hdiutil attach Voicebox_0.4.5_aarch64.dmg
xcrun stapler validate "/Volumes/Voicebox 0.4.5/Voicebox.app"
spctl -a -vvv -t open --context context:primary-signature "/Volumes/Voicebox 0.4.5/Voicebox.app"
codesign --verify --deep --strict --verbose=2 "/Volumes/Voicebox 0.4.5/Voicebox.app"
codesign -dv --verbose=4 "/Volumes/Voicebox 0.4.5/Voicebox.app/Contents/MacOS/voicebox-server"
```

最后一个命令是关键——查找 `flags=0x10000(runtime)` 和 `Timestamp=` 行。如果缺少任何一个，则 sidecar（辅助程序）就是失败的原因。

`spctl -t install`（0.4.3 验证时使用的）是一个不同的策略，可能在 `-t open` 失败时通过——任何未来的验证都应使用 `-t open --context context:primary-signature` 以匹配 Homebrew 审计运行的内容。

## 阶段

### 阶段 1 — 确认失败模式

在一个全新的 Sequoia 环境或没有信任状态的 VM 快照上拉取 0.4.5 DMG。运行上述诊断块。记录确切的失败命令及其 CSSMERR / 拒绝原因。这将在我们更改工作流之前区分三种假设。

### 阶段 2 — 在发布工作流中显式签名 sidecars（辅助程序）

在 tauri-action 的构建步骤和 `release.yml` 中已有的 DMG-notarization（公证）步骤之间，添加一个步骤，使用以下参数重新签名 `Voicebox.app/Contents/MacOS/` 下存在的每个 `externalBin`：

- `--options=runtime`（hardened runtime（强化运行时））
- `--timestamp`（安全时间戳）
- `--entitlements` 指向 `Entitlements.plist` 或 sidecar（辅助程序）特定的子集
- 与外部应用程序使用的相同 `APPLE_SIGNING_IDENTITY`

之后重新签名外部的 `.app`，使其 seal（封印）覆盖更新后的嵌套签名。

覆盖 0.4.x 上的 `voicebox-server` 以及从 0.5.0 开始的两个 sidecars（辅助程序）。

### 阶段 3 — 重新公证并钉选 `.app`

在 sidecars（辅助程序）重新签名后，外部 bundle（包）的公证票据已过时。将 `.app`（压缩后）提交给 `notarytool`，等待，然后运行 `xcrun stapler staple Voicebox.app`。这将票据直接放在 `.app` 上，使得 `spctl -t open` 审计无需在线票据查找即可通过。

然后从已钉选的 `.app` 重建 DMG，并保留现有的 DMG 级别公证/钉选步骤——它仍然有助于 Finder 拖拽安装。

### 阶段 4 — 发布工作流中的 CI 验证门控

在上传之前，在工作流内部对构建的工件运行相同的四个诊断命令。如果任何命令失败，则失败发布作业，而不是发布一个 Homebrew（以及 Sequoia Finder 用户）会拒绝的 DMG。这是在 0.4.3 和 0.4.5 尝试耗费 PR 审查周期之前本应捕获它们的检查。

### 阶段 5 — 重新请求 Homebrew CI

一旦标记的发布版本在本地通过阶段 4，推送 cask 更新到 #260314。预期 `test voicebox (macos-15, arm)` 和 `test voicebox (macos-15-intel, intel)` 会变绿。

## 未解决问题

- tauri-action v0.6 是否将 `APPLE_API_KEY_PATH` 传递给打包器的公证路径，还是依赖于钉选步骤已设置的 `~/.appstoreconnect/private_keys/AuthKey_*.p8` 自动发现？如果是前者不起作用，tauri 可能正在签名但从未公证 `.app`，这将导致票据完全缺失而不是过时。值得在完整的发布作业日志上运行 `grep -i notariz`。
- 如果阶段 2 解决了 macOS 15 的失败，重新评估 0.4.3 的 DMG 钉选步骤是否仍然需要。保留它成本低廉且有助于 Finder 打开的情况，因此默认保留它。