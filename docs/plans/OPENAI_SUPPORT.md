# OpenAI API 兼容性

**状态：** 计划在 v0.2.0 版本中实现

**议题：** [#10 OpenAI API 兼容性](https://github.com/jamiepine/voicebox/issues/10)

## 概述

此功能将暴露与 OpenAI 兼容的端点，使任何支持 OpenAI Audio API 的工具、库或应用程序都能将 Voicebox 作为本地替代方案直接使用。

```mermaid
flowchart LR
    subgraph clients [外部客户端]
        SDK[OpenAI SDK]
        Curl[curl / HTTP]
        Apps[第三方应用]
    end
    
    subgraph voicebox [Voicebox 服务器]
        OpenAI["/v1/audio/* 端点"]
        TTS[TTSModel]
        Whisper[WhisperModel]
        Profiles[语音配置]
    end
    
    SDK --> OpenAI
    Curl --> OpenAI
    Apps --> OpenAI
    OpenAI --> TTS
    OpenAI --> Whisper
    OpenAI --> Profiles
```

## 使用场景

- **OpenAI SDK 用户**：`openai.audio.speech.create()` 可直接与 Voicebox 配合使用
- **LLM 框架**：LangChain、AutoGen 等可使用 Voicebox 进行 TTS（文本转语音）
- **Shell 脚本**：从 OpenAI 文档复制粘贴的 `curl` 命令可直接运行
- **现有集成**：任何期望使用 OpenAI API 的工具无需修改代码即可运行

## 需要实现的端点

### 1. `POST /v1/audio/speech`（TTS）

OpenAI 规范：https://platform.openai.com/docs/api-reference/audio/createSpeech

**请求：**

```json
{
  "model": "tts-1",
  "input": "Hello world!",
  "voice": "alloy",
  "response_format": "mp3",
  "speed": 1.0
}
```

**响应：** 音频文件（mp3、wav、opus、aac、flac、pcm）

**语音映射策略：**

- `voice` 参数映射到 Voicebox 配置名称（不区分大小写）
- 如果未匹配，则使用可配置的默认配置
- 支持特殊语法：`voice: "profile:uuid"` 用于显式指定配置 ID

### 2. `POST /v1/audio/transcriptions`（Whisper）

OpenAI 规范：https://platform.openai.com/docs/api-reference/audio/createTranscription

**请求：**（multipart/form-data）

- `file`：音频文件
- `model`："whisper-1"
- `language`：可选的语言提示
- `response_format`：json、text、srt、verbose_json、vtt

**响应：**

```json
{
  "text": "Hello world!"
}
```

## 实现细节

### 新文件：`backend/openai_compat.py`

创建一个专用模块，其中包含用于 OpenAI 兼容端点的 APIRouter：

```python
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Literal, Optional

router = APIRouter(prefix="/v1/audio", tags=["OpenAI 兼容"])

class SpeechRequest(BaseModel):
    model: str = "tts-1"
    input: str
    voice: str = "alloy"
    response_format: Literal["mp3", "wav", "opus", "aac", "flac", "pcm"] = "mp3"
    speed: float = 1.0

@router.post("/speech")
async def create_speech(request: SpeechRequest, db: Session = Depends(get_db)):
    # 1. 将语音名称映射到配置
    # 2. 使用现有的 TTSModel 生成音频
    # 3. 转换为请求的格式
    # 4. 返回音频流
    ...

@router.post("/transcriptions")
async def create_transcription(
    file: UploadFile = File(...),
    model: str = Form("whisper-1"),
    language: Optional[str] = Form(None),
    response_format: str = Form("json"),
):
    # 1. 保存上传的文件
    # 2. 使用现有的 WhisperModel 进行转录
    # 3. 以请求的格式返回
    ...
```

### 语音配置解析

在 [backend/profiles.py](backend/profiles.py) 中添加辅助函数：

```python
async def resolve_voice_for_openai(voice: str, db: Session) -> Optional[VoiceProfile]:
    """
    将 OpenAI 语音参数解析为 Voicebox 配置。
    
    优先级：
    1. 精确的配置名称匹配（不区分大小写）
    2. 配置 ID 匹配（如果 voice 以 "profile:" 开头）
    3. 配置文件中的默认配置
    4. 第一个可用的配置
    """
    ...
```

### 音频格式转换

在 [backend/utils/audio.py](backend/utils/audio.py) 中添加转换工具：

```python
def convert_audio_format(
    audio: np.ndarray,
    sample_rate: int,
    target_format: str,  # mp3、wav、opus、aac、flac、pcm
) -> bytes:
    """使用 ffmpeg 或 pydub 将音频转换为目标格式。"""
    ...
```

### 配置

在 [backend/config.py](backend/config.py) 中添加：

```python
# OpenAI API 兼容性
OPENAI_COMPAT_ENABLED = True
OPENAI_COMPAT_DEFAULT_VOICE = None  # 默认语音的配置 ID 或名称
OPENAI_COMPAT_REQUIRE_AUTH = False  # 是否需要 API 密钥验证
OPENAI_COMPAT_API_KEY = None        # 如果设置，则以此进行验证
```

### 与 main.py 的集成

在 [backend/main.py](backend/main.py) 中引入路由器：

```python
from . import openai_compat

# 添加 OpenAI 兼容路由
if config.OPENAI_COMPAT_ENABLED:
    app.include_router(openai_compat.router)
```

## 流式传输支持（未来增强）

初始实现返回完整的音频。流式传输可以后续添加：

```python
@router.post("/speech")
async def create_speech(request: SpeechRequest):
    if request.stream:
        return StreamingResponse(
            generate_audio_chunks(request),
            media_type=f"audio/{request.response_format}"
        )
    ...
```

## 测试

实现后的使用示例：

```bash
# 使用 curl 进行 TTS
curl http://localhost:8000/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "tts-1", "input": "Hello!", "voice": "MyProfile"}' \
  --output speech.mp3

# 使用 OpenAI Python SDK
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="unused")
response = client.audio.speech.create(
    model="tts-1",
    voice="MyProfile",
    input="Hello world!"
)
response.stream_to_file("output.mp3")

# 转录
curl http://localhost:8000/v1/audio/transcriptions \
  -F file=@audio.mp3 \
  -F model="whisper-1"
```

## 安全考虑

- 可选的 API 密钥验证（用于共享部署）
- 端点限流
- 输入长度限制（与现有的 `/generate` 端点相同）

## 依赖项

- `pydub` 或 `ffmpeg-python` 用于音频格式转换（mp3、opus 等）
- 无需更改现有的 TTS/Whisper 模型代码