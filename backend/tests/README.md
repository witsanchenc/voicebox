# 后端测试（Backend Tests）

用于调试和验证后端功能的手动测试脚本。

## 测试文件

### `test_generation_progress.py`
测试带有 SSE（Server-Sent Events，服务器推送事件）进度监控的 TTS（Text-to-Speech，文本转语音）生成，以识别用户即使在模型已缓存时仍看到下载进度的 UX（User Experience，用户体验）问题。

**使用方法：**
```bash
cd backend
python tests/test_generation_progress.py
```

**前置条件：**
- 服务器必须正在运行（`python main.py`）
- 至少存在一个语音配置文件（voice profile）

### `test_real_download.py`
测试带有 SSE 进度监控的实际模型下载。

**使用方法：**
```bash
cd backend
# 先删除缓存以强制重新下载
rm -rf ~/.cache/huggingface/hub/models--openai--whisper-base
python tests/test_real_download.py
```

**前置条件：**
- 服务器必须正在运行（`python main.py`）

### `test_progress.py`
针对 ProgressManager 和 HFProgressTracker 功能的单元测试。

**使用方法：**
```bash
cd backend
python tests/test_progress.py
```

### `test_check_progress_state.py`
用于检查 ProgressManager 和 TaskManager 内部状态的调试脚本。

**使用方法：**
```bash
cd backend
python tests/test_check_progress_state.py
```

## 说明

这些是手动测试脚本，而非自动化单元测试。它们旨在用于：
- 调试进度跟踪问题
- 验证 SSE 事件流
- 监控实时下载行为
- 在开发过程中检查内部状态