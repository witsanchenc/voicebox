# Python 风格指南

目标：**Python 3.12+** | 格式化工具/代码检查工具：**Ruff** | 配置文件：`backend/pyproject.toml`

本指南统一了后端使用的编码规范，并规定了重构阶段（第 3-6 阶段）所编写代码的目标风格。现有代码应逐步迁移——不要在无关的 Pull Request（拉取请求）中重新格式化整个文件。

---

## 格式化

由 `ruff format` 强制执行（兼容 Black）。

- **行长度**：120 个字符。
- **缩进**：4 个空格。不使用制表符。
- **尾随逗号**：多行函数签名、参数、集合中必需。
- **引号**：字符串使用双引号（`"`）。在 f-string 表达式和 f-string 内的字典键中，如果避免转义可以提高可读性，则可以使用单引号。

运行：`ruff format backend/`

---

## 导入

由 ruff 的 `isort` 规则（规则集 `I`）强制执行。

**分组**——三个块，之间用空行分隔：

```python
import asyncio                          # 1. 标准库
from pathlib import Path

import numpy as np                      # 2. 第三方库
from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from backend.config import get_data_dir  # 3. 本地（绝对导入）
from .database import get_db            #    或相对导入
```

**规则：**
- 在 `backend` 包内，对于同级/子模块使用**相对导入**：`from .database import get_db`，`from ..utils.audio import load_audio`。
- 对于入口点（`main.py`、`server.py`）的顶层引用，可以使用绝对导入。
- 绝不使用通配符导入（`from module import *`）。
- 当有 4 个及以上名称时，`from X import Y` 每行一个导入；少于 4 个时，逗号分隔是可以的。
- **惰性导入**对于函数内部的重量级依赖项（torch、transformers、mlx）是可接受的，以减少启动时间。添加注释：`# lazy: heavy import`（惰性：重量级导入）。

---

## 类型注解

Python 3.12 意味着我们**原生使用内置泛型和联合语法**。不需要 `from __future__ import annotations`，不需要 `typing.List`/`typing.Dict`。

```python
# 正确
def process(items: list[str], config: dict[str, int] | None = None) -> tuple[int, str]: ...

# 错误
from typing import List, Dict, Optional, Tuple
def process(items: List[str], config: Optional[Dict[str, int]] = None) -> Tuple[int, str]: ...
```

**需要注解的内容：**
- 所有公共函数签名（参数 + 返回类型）。
- 私有函数：至少需要参数注解；鼓励添加返回类型注解。
- 模块级变量：仅当类型从赋值中不明显时才需要。
- 路由处理器：参数通过 FastAPI 的依赖注入进行注解。当路由不使用 `response_model` 时，添加显式的 `-> SomeResponse` 返回类型。

**仍然需要从 `typing` 导入的类型**（没有内置等价物）：
`Literal`、`TypeAlias`、`Protocol`、`runtime_checkable`、`Callable`、`Any`、`ClassVar`、`TypeVar`、`overload`、`TYPE_CHECKING`。

对于抽象类型使用 `collections.abc`：`Sequence`、`Mapping`、`Iterable`、`Iterator`、`Generator`。

---

## 命名

| 项目 | 约定 | 示例 |
|-------|-----------|---------|
| 模块 | `snake_case` | `task_queue.py` |
| 类 | `PascalCase` | `ProgressManager` |
| 函数 / 方法 | `snake_case` | `create_profile` |
| 变量 | `snake_case` | `sample_rate` |
| 常量 | `UPPER_SNAKE_CASE` | `DEFAULT_SAMPLE_RATE` |
| 私有 | `_leading_underscore` | `_generation_queue` |
| 类型别名 | `PascalCase` | `EffectChain = list[dict[str, Any]]` |

**特定约定：**
- 数据库 ORM 模型导入时使用 `DB` 前缀别名：`from .database import VoiceProfile as DBVoiceProfile`。
- Pydantic 模型使用描述性后缀：`VoiceProfileCreate`、`VoiceProfileResponse`、`GenerationRequest`。
- 后端类使用引擎名称前缀：`MLXTTSBackend`、`PyTorchSTTBackend`。

---

## 文档字符串

**Google 风格**。所有公共函数、类和模块都需要。

```python
def combine_voice_prompts(
    profile_dir: Path,
    *,
    target_sr: int = 24000,
) -> tuple[np.ndarray, int]:
    """加载并连接一个配置文件的的所有语音提示文件。

    从配置文件目录读取 .wav/.mp3/.flac 文件，重采样到
    目标采样率，归一化，并连接成一个数组。

    Args:
        profile_dir: 包含音频文件的语音配置文件目录路径。
        target_sr: 输出的目标采样率。默认为 24000。

    Returns:
        元组 (连接后的音频数组, 采样率)。

    Raises:
        FileNotFoundError: 如果 profile_dir 不存在。
        ValueError: 如果没有找到有效的音频文件。
    """
```

对于简单的函数，**简短形式**是可以的：

```python
def get_db_path() -> Path:
    """获取 SQLite 数据库文件的路径。"""
```

**何时跳过**：对于大约 5 行以下的私有辅助函数，且其名称和签名已使意图显而易见时。

**模块文档字符串**：每个文件顶部用一句话描述其用途。

```python
"""语音配置文件 CRUD 操作。"""
```

---

## 注释

注释解释**为什么**，而不是**是什么**。如果代码需要注释来解释它做了什么，那么代码应该被重写得更清晰。例外情况是不明显的性能选择、外部约束以及并发/竞态条件推理——这些总是需要注释。

### 无章节分隔符

不要使用 ASCII 分隔符在文件中创建视觉章节：

```python
# 错误 -- 以下任何形式：
# ============================================
# 生成端点
# ============================================

# ---------------------------------------------------------------------------
# 设备检测
# ---------------------------------------------------------------------------

# --- 加载模型 --------------------------------------------------
```

如果一个文件需要章节分隔符才能导航，那么这个文件太长了。将其拆分为模块。在一个函数内部，如果你需要标记的章节来跟踪逻辑，请将这些章节提取为命名函数。

### 行内注释

当行内注释（行尾注释）能添加代码无法表达的信息时，可以使用：

```python
# 正确 -- 解释不明显的约束或提供上下文：
audio, sr = load_audio(path, sr=24000)  # Qwen 期望 24kHz 单声道
_generation_queue: asyncio.Queue = None  # type: ignore  # 在启动时初始化
"tauri://localhost",         # Tauri webview（macOS）

# 错误 -- 重述代码：
# 检查配置文件名称是否已存在
existing = db.query(DBVoiceProfile).filter_by(name=data.name).first()

# 从数据库中删除
db.delete(sample)

# 更新字段
profile.name = data.name
```

删除那些叙述下一行代码明显在做什么的注释。如果函数名、变量名或方法调用已经传达了意图，那么注释就是噪音。

### 块注释

使用块注释进行**为什么**的解释——约束、变通方法、不明显的决策：

```python
# PyInstaller + multiprocessing：子进程使用内部参数重新执行冻结的二进制文件。
# freeze_support() 处理此情况并提前退出。
multiprocessing.freeze_support()

# 将所有状态为 "generating" 的过期记录标记为失败——这些是
# 之前被中途杀死的进程留下的残留。
db.query(Generation).filter_by(status="generating").update({"status": "failed"})
```

保持块注释简洁。两到三行是正常的。如果你需要一段文字，它可能属于文档字符串或设计文档。

### Linter/类型检查器抑制

在 `noqa` 和 `type: ignore` 之后始终添加理由：

```python
import intel_extension_for_pytorch  # noqa: F401 -- 副作用导入启用 XPU
_queue: asyncio.Queue = None  # type: ignore[assignment]  # 在启动时初始化
```

不允许使用没有解释的裸 `# noqa` 或 `# type: ignore`。

### TODO / FIXME

谨慎使用。每个 `TODO` 必须包含一个关于需要做什么的简要描述。不要将其用作正确跟踪工作的替代品：

```python
# TODO: 一旦 CRUD 模块迁移完成（第 5 阶段），替换为异步 SQLAlchemy
result = await asyncio.to_thread(profiles.get_profile, profile_id, db)
```

永远不要提交 `HACK`、`XXX` 或 `FIXME`——修复问题或提交一个 Issue（问题）。

### 注释掉的代码

删除它。这就是 git 的用途。如果你需要记录某些内容被有意移除，一个简短的墓碑注释是可以接受的：

```python
# 移除了仅检查 config.json 的检查——过于宽松，无法确认权重文件存在。
```

---

## 错误处理

重构正在标准化一个**两层模式**：

### 1. 领域层——抛出普通异常

CRUD 模块和服务抛出 `ValueError`、`FileNotFoundError`，或者（重构后）在 `backend/errors.py` 中定义的自定义异常：

```python
# backend/errors.py  （将在第 4 阶段创建）
class NotFoundError(Exception):
    """当请求的资源不存在时抛出。"""

class ConflictError(Exception):
    """当违反唯一性约束时抛出。"""
```

```python
# 在服务或 CRUD 模块中：
raise NotFoundError(f"配置文件 {profile_id} 未找到")
```

### 2. 路由层——转换为 HTTPException

路由处理器捕获领域异常并进行转换：

```python
@router.post("/profiles")
async def create_profile(data: VoiceProfileCreate, db: Session = Depends(get_db)):
    try:
        return await profiles.create_profile(data, db)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=str(e))
```

**后台任务**广泛地捕获 `Exception`，使用 `logger.exception()` 记录日志，并将任务状态更新为 `"failed"`。

**绝不**：静默吞下异常、使用裸 `except:` 或捕获 `BaseException`。

---

## 异步

### 重构规则

1. **除非函数需要 await 某些内容，否则不要声明 `async def`。** 一些服务模块仍然声明了 `async def` 但没有 await——这些应该迁移为同步函数，并在路由层使用 `asyncio.to_thread()`，或者迁移为真正的异步 SQLAlchemy。
2. **CPU 密集型工作**（音频处理、numpy 操作）通过 `asyncio.to_thread()` 进行：
   ```python
   audio, sr = await asyncio.to_thread(load_audio, source_path)
   ```
3. **GPU 密集型 TTS 推理**通过生成队列（`services/task_queue.py`）进行序列化。永远不要直接从路由处理器调用后端的 `generate()`。
4. **即发即弃任务**：使用 `asyncio.create_task()` 并跟踪任务引用以防止垃圾回收：
   ```python
   task = asyncio.create_task(some_coro())
   _background_tasks.add(task)
   task.add_done_callback(_background_tasks.discard)
   ```

---

## 日志记录

使用 `logging` 模块。不要使用 `print()`。

```python
import logging

logger = logging.getLogger(__name__)

logger.info("正在加载模型 %s 到 %s", model_name, device)
logger.warning("缓存未命中 %s，正在下载", repo_id)
logger.exception("生成 %s 失败")  # 自动记录回溯信息
```

**规则：**
- 在日志调用中使用 `%s` 风格的占位符（不要使用 f-string）。这可以避免在日志级别被过滤掉时格式化字符串。
- 在 `except` 块内使用 `logger.exception()`——它会捕获回溯信息。
- 日志记录器名称应为 `__name__`（生成 `backend.utils.audio` 等）。
- 在重构过程中，当接触到相关文件时，应将现有的 `print()` 调用迁移为日志记录。

---

## 常量

- 在主要使用它们的文件中，在**模块级别**定义。
- 使用 `UPPER_SNAKE_CASE`。
- 共享/跨切面的常量（采样率、文件大小限制、CORS 源）在 Phase 6 整合后放入 `backend/config.py`。
- 函数体中的魔法数字应提取为命名常量：
  ```python
  # 错误
  if len(audio) > 24000 * 60 * 10:

  # 正确
  MAX_AUDIO_DURATION_SAMPLES = SAMPLE_RATE * 60 * 10
  if len(audio) > MAX_AUDIO_DURATION_SAMPLES:
  ```

---

## 函数签名

- 对于具有 3 个及以上参数的函数，尤其是当多个参数共享相同类型时，使用**仅关键字参数**（在 `*` 之后）：
  ```python
  def is_model_cached(
      hf_repo: str,
      *,
      weight_extensions: tuple[str, ...] = (".safetensors", ".bin"),
      required_files: list[str] | None = None,
  ) -> bool:
  ```
- 当签名超过约 100 个字符或有 3 个及以上参数时，参数放在**单独的行**上。
- 在多行签名的最后一个参数后添加**尾随逗号**。
- 默认值与参数在同一行。

---

## 字符串格式化

- 运行时字符串构造使用 **f-string**。
- 日志调用使用 **`%s` 风格**（惰性求值）。
- **`.format()`**：避免使用；优先使用 f-string。

---

## 测试

框架：**pytest** 配合 `pytest-asyncio`。

- 测试文件：`backend/tests/` 中的 `test_<module>.py`。
- 使用 `conftest.py` 存放共享的 Fixture（数据库会话、测试客户端、模拟后端）。
- 将相关测试分组到类中：`class TestProfileCRUD:`。
- 对异步测试使用 `@pytest.mark.asyncio`。
- 使用 `@pytest.mark.parametrize` 减少重复。
- 手动集成脚本保留在 `tests/` 中，但需明确标记（文件名前缀 `manual_` 或在 `tests/README.md` 中记录）。

---

## 项目布局

```
backend/
  app.py              # FastAPI 应用工厂，CORS，生命周期事件
  main.py             # 入口点（导入 app，运行 uvicorn）
  config.py           # 数据目录路径
  models.py           # Pydantic 请求/响应模式
  server.py           # Tauri 侧车启动器，父进程 PID 看门狗
  routes/             # 精简的 HTTP 处理器（验证、委派、响应格式化）
  services/           # 业务逻辑，CRUD，编排
  backends/           # TTS/STT 引擎实现
  database/           # ORM 模型，会话管理，迁移，种子数据
  utils/              # 共享工具（音频、效果、缓存、进度）
  tests/              # pytest 测试套件
```

---

## Ruff 采用

`pyproject.toml` 配置了 ruff 用于代码检查和格式化。运行：

```bash
# 代码检查（检查）
ruff check backend/

# 代码检查（自动修复）
ruff check backend/ --fix

# 格式化
ruff format backend/
```

在你接触文件时，逐个文件地引入 ruff 修复。不要一次性对整个代码库运行 `--fix`——这会产生无法审查的差异。