# E2E 测试夹具（E2E Test Fixtures）

在运行 `test_all_models_e2e.py` 之前，请在此处放置两个文件：

- `reference_voice.wav` — 一个干净的语音样本，单声道，16–24 kHz，时长约 5–15 秒。
- `reference_voice.txt` — 该 WAV 文件的**精确**转录文本（单行，无需末尾换行符）。

这些文件用于为每个支持语音克隆的引擎（qwen、luxtts、chatterbox、chatterbox_turbo、tada）创建克隆语音配置文件。如果其中包含个人音频，请将其排除在版本控制之外——默认情况下，此目录未被 `.gitignore` 忽略，因此如有需要，请在本地将其添加到 `.gitignore` 中。

您可以通过以下命令将测试指向不同的文件：

```
python backend/tests/test_all_models_e2e.py \
  --reference-wav /path/to/your.wav \
  --reference-text "exact transcription here"
```