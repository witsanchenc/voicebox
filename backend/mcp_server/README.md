# Voicebox MCP 服务器

本地 **Model Context Protocol（模型上下文协议）** 服务器 — 让任何支持 MCP 的智能体
（Claude Code、Cursor、Windsurf、VS Code MCP 扩展等）能够使用您克隆的声音
朗读文本、转录音频以及浏览捕获内容。

该服务器与 Voicebox 的其他部分运行在同一个 `uvicorn` 进程中，
并挂载在 `/mcp` 路径下（Streamable HTTP 传输协议）。

## 安装到您的智能体

推荐方式 — 直接 HTTP 连接：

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

备用方式 — stdio shim（当客户端不支持 HTTP MCP 时）。
`voicebox-mcp` 二进制文件随 Voicebox.app 捆绑包一同提供：

```json
{
  "mcpServers": {
    "voicebox": {
      "command": "/Applications/Voicebox.app/Contents/MacOS/voicebox-mcp",
      "env": { "VOICEBOX_CLIENT_ID": "claude-code" }
    }
  }
}
```

Claude Code 单行命令：

```
claude mcp add voicebox \
  --transport http \
  --url http://127.0.0.1:17493/mcp \
  --header "X-Voicebox-Client-Id: claude-code"
```

## 工具

| 名称 | 用途 |
|---|---|
| `voicebox.speak`          | 使用语音配置文件朗读文本。返回一个可轮询的生成 ID。 |
| `voicebox.transcribe`     | 对 base64 编码的音频数据或绝对本地路径进行 Whisper 转录。 |
| `voicebox.list_captures`  | 最近的捕获内容（听写/录音/文件）及其转录文本。 |
| `voicebox.list_profiles`  | 可用的语音配置文件（克隆 + 预设）。 |

所有工具按以下优先级解析语音配置文件：

1. 显式指定的 `profile` 参数（名称或 ID — 不区分大小写）
2. 由 `X-Voicebox-Client-Id` 键控的按客户端绑定
3. `capture_settings.default_playback_voice_id`（全局默认值）

绑定可通过 `GET|PUT /mcp/bindings` 或在应用程序的
设置 → MCP 中进行管理。

## 使用 MCP Inspector 调试

```
npx @modelcontextprotocol/inspector http://127.0.0.1:17493/mcp
```

指向该 URL，点击"List tools"，先调用 `voicebox.list_profiles`
确认连接正常，然后调用 `voicebox.speak` 进行端到端测试。

## 非 MCP REST 接口

`POST /speak` 是为不支持 MCP 的调用方（shell 脚本、ACP、A2A）
提供的同一代码路径的轻量封装：

```
curl -X POST http://127.0.0.1:17493/speak \
  -H 'Content-Type: application/json' \
  -H 'X-Voicebox-Client-Id: claude-code' \
  -d '{"text":"构建完成。","profile":"Morgan"}'
```

## 代码结构

```
backend/mcp_server/
├── __init__.py      # 重新导出 mount_into
├── server.py        # build_mcp_server() + mount_into(app)
├── tools.py         # @mcp.tool() 实现
├── context.py       # ClientIdMiddleware + current_client_id ContextVar
├── resolve.py       # 配置文件解析优先级
├── events.py        # 用于 /events/speak pill SSE 的发布/订阅队列
└── README.md        # 您当前所在位置

backend/mcp_shim/    # stdio ↔ Streamable-HTTP 代理（参见其 README）
```

该包名为 **`mcp_server`**，而非 `mcp`，以避免遮蔽
FastMCP 内部导入的已安装 `mcp` PyPI 包。