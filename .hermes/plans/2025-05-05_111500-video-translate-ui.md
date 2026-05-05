# Video Translation UI — Implementation Plan

## Goal

Build a complete frontend UI for the video translation feature in VoiceBox. The UI should allow users to:
1. Load/upload a video file
2. See original transcript and translated text side-by-side
3. Edit translated text before TTS synthesis
4. Execute translation with progress feedback
5. Preview/play original and translated audio tracks
6. Download the final translated video

## Current State

### Backend (exists)
- `backend/services/video_translate.py` — Full pipeline: STT → Translate → TTS → Merge (synchronous, single-call)
- `backend/routes/video_translate.py` — `POST /video-translate` endpoint (file upload → FileResponse)
- **Problem**: Current endpoint is synchronous (blocks until complete), no step-by-step control, no progress SSE, no ability to edit translations mid-pipeline

### Frontend (no video translate UI yet)
- Tauri + React + TanStack Router + React Query + Tailwind
- Sidebar with tabs (MainEditor, Stories, Captures, Voices, Effects, Models, Settings)
- `app/src/lib/api/client.ts` — Manual API client (not auto-generated)
- i18n via react-i18next (en, ja, zh-CN, zh-TW)

---

## Proposed Approach

Refactor the backend into a **multi-step pipeline** with a shared work directory, then build a new `VideoTranslateTab` component.

---

## Step-by-Step Plan

### Phase 1: Backend — Multi-Step Pipeline API

#### 1.1 New service: `backend/services/video_translate_pipeline.py`

Break the monolithic `translate_video()` into discrete async steps, each storing intermediate results in a work directory:

```
work_dir = captures/vtranslate_{work_id}/
├── input.mp4                 # uploaded video
├── audio_16k.wav             # extracted audio
├── segments.json             # [{start, end, text}] after STT
├── translations.json         # [{start, end, original, translated}] after translate
├── translated_full.wav       # assembled TTS audio
└── output.mp4                # final merged video
```

Pipeline steps:
1. **upload_and_extract** — Save video, extract audio via ffmpeg → return `work_id`
2. **transcribe** — Run chunked STT on extracted audio → write `segments.json` → return segments
3. **translate** — LLM translate each segment → write `translations.json` → return translations
4. **update_translation** — PATCH a single segment's translated text (for user edits)
5. **generate_tts** — Run TTS for each segment, speed-adjust, concatenate → write `translated_full.wav`
6. **merge_video** — Merge translated audio with original video → write `output.mp4`

Each step reports progress via an in-memory event emitter (dict of `work_id → progress events`).

#### 1.2 New route: `backend/routes/video_translate_v2.py`

Endpoints:

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/v2/video-translate/upload` | Upload video, extract audio → `{work_id, duration, filename}` |
| `GET` | `/v2/video-translate/{work_id}/segments` | Run STT → `{segments: [{start, end, text}]}` |
| `GET` | `/v2/video-translate/{work_id}/translate` | Run translation → `{translations: [{start, end, original, translated}]}` |
| `PATCH` | `/v2/video-translate/{work_id}/translation` | Update a segment's translated text `{index, text}` |
| `POST` | `/v2/video-translate/{work_id}/generate` | Run TTS + merge → SSE progress stream, final: `{output_video, ...}` |
| `GET` | `/v2/video-translate/{work_id}/preview/audio?type=original\|translated` | Stream audio for preview |
| `GET` | `/v2/video-translate/{work_id}/download` | Download final video |
| `DELETE` | `/v2/video-translate/{work_id}` | Cleanup work directory |

SSE progress events for `/generate`:
```
event: progress
data: {"step": "tts", "current": 3, "total": 10, "message": "Generating TTS for segment 3/10"}

event: complete
data: {"output_video": "/path/to/output.mp4", "transcript": "...", "translation": "..."}
```

#### 1.3 Register new router

Add `video_translate_v2_router` to `backend/routes/__init__.py`.

---

### Phase 2: Frontend — API Client

#### 2.1 Add video translate methods to `app/src/lib/api/client.ts`

```typescript
// Video Translate V2
async uploadVideoForTranslation(file: File): Promise<VideoTranslateUploadResponse>
async getSegments(workId: string): Promise<VideoTranslateSegmentsResponse>
async translateSegments(workId: string): Promise<VideoTranslateTranslationResponse>
async updateTranslation(workId: string, index: number, text: string): Promise<void>
async generateTranslation(workId: string): Promise<VideoTranslateGenerateResponse>  // SSE
getVideoTranslatePreviewUrl(workId: string, type: 'original' | 'translated'): string
getVideoTranslateDownloadUrl(workId: string): string
async deleteVideoTranslateWork(workId: string): Promise<void>
```

#### 2.2 Add TypeScript types to `app/src/lib/api/types.ts`

```typescript
interface VideoTranslateUploadResponse {
  work_id: string;
  duration: number;
  filename: string;
}

interface TranscriptSegment {
  start: number;
  end: number;
  text: string;
}

interface TranslationSegment extends TranscriptSegment {
  original: string;
  translated: string;
}

interface VideoTranslateSegmentsResponse {
  segments: TranscriptSegment[];
}

interface VideoTranslateTranslationResponse {
  translations: TranslationSegment[];
}
```

---

### Phase 3: Frontend — VideoTranslateTab Component

#### 3.1 New route in `app/src/router.tsx`

Add `/video-translate` route pointing to `VideoTranslateTab`.

#### 3.2 Sidebar entry in `app/src/components/Sidebar.tsx`

Add tab with `Video` (from lucide-react) icon between Captures and Voices.

#### 3.3 Main component: `app/src/components/VideoTranslateTab/VideoTranslateTab.tsx`

Layout (two-pane, similar to CapturesTab):

```
┌─────────────────────────────────────────────────────┐
│  [Upload Button]  Source: [EN ▼]  Target: [ZH ▼]   │
│  TTS Engine: [Kokoro ▼]                             │
├────────────────────┬────────────────────────────────┤
│                    │                                │
│  📹 Video Preview  │  Transcript    │  Translation  │
│  ┌──────────────┐  │  ┌───────────┐ │ ┌───────────┐ │
│  │              │  │  │ Segment 1 │ │ │ Segment 1 │ │
│  │   <video>    │  │  │ Segment 2 │ │ │ Segment 2 │ │
│  │              │  │  │ Segment 3 │ │ │ Segment 3 │ │
│  └──────────────┘  │  └───────────┘ │ └───────────┘ │
│                    │                │               │
│  ▶ ▮▮  0:42/1:23  │  (editable)    │  (editable)   │
│                    │                │               │
│  🎵 Original       │                │               │
│  ▶ ▮▮  ━━━━●━━━   │                │               │
│                    │                │               │
│  🎵 Translated     │                │               │
│  ▶ ▮▮  ━━━━●━━━   │                │               │
│                    │                │               │
├────────────────────┴────────────────────────────────┤
│  [▶ Start Translation]  Progress: ████████░░ 80%    │
│  Step: Generating TTS (8/10 segments)               │
│                                                     │
│  [📥 Download Translated Video]                     │
└─────────────────────────────────────────────────────┘
```

#### 3.4 Sub-components:

- **`VideoPreview.tsx`** — `<video>` element with native controls, loads from work_id
- **`AudioTrackPlayer.tsx`** — Reusable audio player for original/translated tracks (waveform optional, basic play/pause + progress bar for MVP)
- **`SegmentEditor.tsx`** — Scrollable list of segment pairs (original | translated), translated side is editable `<textarea>` per segment
- **`TranslationProgress.tsx`** — Progress bar + step indicator + current segment count
- **`LanguageSelect.tsx`** — Reuse existing `app/src/components/ServerTab/LanguageSelect.tsx`

#### 3.5 State management

Use a local React state machine (no Zustand store needed — this is tab-scoped):

```typescript
type TranslateStep = 
  | 'idle'           // No video loaded
  | 'uploaded'       // Video uploaded, ready for STT
  | 'transcribing'   // STT in progress
  | 'transcribed'    // Segments ready, can translate
  | 'translating'    // LLM translation in progress
  | 'translated'     // Translations ready, user can edit
  | 'generating'     // TTS + merge in progress
  | 'complete';      // Done, can download
```

---

### Phase 4: i18n

Add translation keys to all 4 locale files (`en`, `ja`, `zh-CN`, `zh-TW`):

```json
{
  "videoTranslate": {
    "title": "Video Translate",
    "upload": "Upload Video",
    "uploadHint": "Drop a video file or click to browse",
    "startTranslation": "Start Translation",
    "downloading": "Downloading...",
    "downloadVideo": "Download Translated Video",
    "sourceLanguage": "Source Language",
    "targetLanguage": "Target Language",
    "ttsEngine": "TTS Engine",
    "transcript": "Transcript",
    "translation": "Translation",
    "original": "Original Audio",
    "translated": "Translated Audio",
    "steps": {
      "transcribing": "Transcribing...",
      "translating": "Translating...",
      "generating": "Generating TTS...",
      "merging": "Merging video..."
    },
    "progress": "Step {step} ({current}/{total})",
    "empty": "Upload a video to get started",
    "editHint": "Click on translated text to edit before TTS generation"
  }
}
```

---

## Files Likely to Change

### New files
- `backend/services/video_translate_pipeline.py` — Multi-step pipeline service
- `backend/routes/video_translate_v2.py` — New REST endpoints
- `app/src/components/VideoTranslateTab/VideoTranslateTab.tsx` — Main tab component
- `app/src/components/VideoTranslateTab/VideoPreview.tsx` — Video player
- `app/src/components/VideoTranslateTab/AudioTrackPlayer.tsx` — Audio track player
- `app/src/components/VideoTranslateTab/SegmentEditor.tsx` — Editable segment list
- `app/src/components/VideoTranslateTab/TranslationProgress.tsx` — Progress indicator

### Modified files
- `backend/routes/__init__.py` — Register new router
- `app/src/router.tsx` — Add `/video-translate` route
- `app/src/components/Sidebar.tsx` — Add Video Translate tab
- `app/src/lib/api/client.ts` — Add video translate API methods
- `app/src/lib/api/types.ts` — Add video translate types
- `app/src/i18n/locales/en/translation.json` — English strings
- `app/src/i18n/locales/ja/translation.json` — Japanese strings
- `app/src/i18n/locales/zh-CN/translation.json` — Chinese (Simplified) strings
- `app/src/i18n/locales/zh-TW/translation.json` — Chinese (Traditional) strings

### Existing files to reference (read-only)
- `backend/services/video_translate.py` — Current pipeline logic (reuse core functions)
- `backend/routes/video_translate.py` — Current endpoint (keep for backwards compat)
- `app/src/components/CapturesTab/CapturesTab.tsx` — UI pattern reference
- `app/src/components/ServerTab/LanguageSelect.tsx` — Language dropdown

---

## Tests / Validation

### Backend
- Unit test each pipeline step independently (upload, transcribe, translate, generate, merge)
- Integration test: full pipeline with a short test video
- Test PATCH endpoint for translation edits
- Test SSE progress stream for generate step
- Test cleanup (DELETE endpoint)

### Frontend
- Manual QA: upload video → transcribe → translate → edit → generate → download
- Test edge cases: empty segments, very long videos, unsupported formats
- Test progress UI during long-running operations
- Test audio preview for both original and translated tracks

---

## Risks, Tradeoffs, and Open Questions

### Risks
1. **Backend is single-threaded per TTS inference** — video translation generates TTS for N segments serially. During the "generating" step, the main generation queue is blocked. Consider running video translation outside the generation queue.
2. **Work directory disk space** — Each translation creates temp files (audio chunks, TTS wavs). Need cleanup strategy (DELETE endpoint + optional auto-cleanup after N minutes).
3. **SSE connection stability** — Long-running TTS generation (minutes) over SSE may timeout. Use heartbeats.

### Tradeoffs
1. **Multi-step API vs. single-call with polling** — Multi-step gives user control (edit translations) but adds complexity. Chosen because user explicitly wants to adjust text before TTS.
2. **Separate route (`/v2/`) vs. extending existing** — Separate route avoids breaking existing `POST /video-translate`. Can deprecate old endpoint later.
3. **Local state vs. Zustand store** — Local state is simpler and sufficient since video translate is a single-tab workflow. If cross-tab state is needed later, migrate to store.

### Open Questions
1. Should the video preview embed a `<video>` player or just show a thumbnail? (Plan assumes full `<video>` player)
2. Should translation edits auto-save or require explicit "Save" per segment? (Plan assumes auto-save on blur)
3. Do we need undo/redo for translation edits? (MVP: no)
4. Should we support batch video translation (multiple files)? (MVP: single file)
