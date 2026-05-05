import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Download,
  FileVideo,
  Loader2,
  Play,

  Trash2,
  Upload,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { useToast } from '@/components/ui/use-toast';
import { apiClient } from '@/lib/api/client';
import type {
  TranslationSegment,
  TranscriptSegment,
  VideoTranslateStep,
} from '@/lib/api/types';
import { AudioTrackPlayer } from './AudioTrackPlayer';
import { SegmentEditor } from './SegmentEditor';
import { TranslationProgress } from './TranslationProgress';
import { VideoTranslateTimeline } from './VideoTranslateTimeline';

const VIDEO_MIME = 'video/*,.mp4,.mkv,.avi,.mov,.webm,.flv,.wmv';

/** Language options for source (STT detection) — same as Whisper-supported */
const SOURCE_LANGUAGES: Array<{ value: string; label: string }> = [
  { value: 'en', label: 'English' },
  { value: 'zh', label: '中文' },
  { value: 'ja', label: '日本語' },
  { value: 'ko', label: '한국어' },
  { value: 'es', label: 'Español' },
  { value: 'fr', label: 'Français' },
  { value: 'de', label: 'Deutsch' },
  { value: 'pt', label: 'Português' },
  { value: 'ru', label: 'Русский' },
  { value: 'it', label: 'Italiano' },
];

/** TTS engine options */
const TTS_ENGINES = [
  { value: 'kokoro', label: 'Kokoro' },
  { value: 'qwen', label: 'Qwen' },
  { value: 'chatterbox', label: 'Chatterbox' },
];

/** Target languages for TTS (subset supported by common engines) */
const TARGET_LANGUAGES: Array<{ value: string; label: string }> = [
  { value: 'zh', label: '中文' },
  { value: 'en', label: 'English' },
  { value: 'ja', label: '日本語' },
  { value: 'ko', label: '한국어' },
  { value: 'es', label: 'Español' },
  { value: 'fr', label: 'Français' },
  { value: 'de', label: 'Deutsch' },
  { value: 'pt', label: 'Português' },
  { value: 'hi', label: 'हिन्दी' },
  { value: 'it', label: 'Italiano' },
];

function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function VideoTranslateTab() {
  const { t } = useTranslation();
  const { toast } = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);

  // ── State ────────────────────────────────────────────────────────────
  const [step, setStep] = useState<VideoTranslateStep>('idle');
  const [workId, setWorkId] = useState<string | null>(null);
  const [filename, setFilename] = useState<string>('');
  const [duration, setDuration] = useState<number>(0);
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [translations, setTranslations] = useState<TranslationSegment[]>([]);

  // Settings
  const [sourceLanguage, setSourceLanguage] = useState<string>('en');
  const [targetLanguage, setTargetLanguage] = useState<string>('zh');
  const [ttsEngine, setTtsEngine] = useState<string>('kokoro');

  // Progress
  const [progressPercent, setProgressPercent] = useState<number>(0);
  const [progressMessage, setProgressMessage] = useState<string>('');
  const [generateProgress, setGenerateProgress] = useState<{ current: number; total: number } | null>(null);

  // Result
  const [, setResult] = useState<any>(null);

  // Timeline playback
  const [currentTime, setCurrentTime] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);

  // Track states (mute, lock, solo, visible)
  const [trackStates, setTrackStates] = useState<Record<string, { locked?: boolean; muted?: boolean; solo?: boolean; visible?: boolean }>>({});

  // Abort controller for SSE
  const abortRef = useRef<AbortController | null>(null);

  // ── Video time tracking ──────────────────────────────────────────────
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    const onTimeUpdate = () => setCurrentTime(video.currentTime);
    const onPlay = () => setIsPlaying(true);
    const onPause = () => setIsPlaying(false);
    const onDurationChange = () => {
      if (video.duration && isFinite(video.duration)) {
        setDuration(video.duration);
      }
    };
    video.addEventListener('timeupdate', onTimeUpdate);
    video.addEventListener('play', onPlay);
    video.addEventListener('pause', onPause);
    video.addEventListener('durationchange', onDurationChange);
    return () => {
      video.removeEventListener('timeupdate', onTimeUpdate);
      video.removeEventListener('play', onPlay);
      video.removeEventListener('pause', onPause);
      video.removeEventListener('durationchange', onDurationChange);
    };
  }, [workId]);

  // ── Handlers ─────────────────────────────────────────────────────────

  const handleFileSelect = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    setStep('uploaded');
    setProgressMessage('Uploading video...');
    setProgressPercent(10);

    try {
      const res = await apiClient.uploadVideoForTranslation(file);
      setWorkId(res.work_id);
      setFilename(res.filename);
      setDuration(res.duration);
      setProgressPercent(100);
      setProgressMessage('Upload complete');
      toast({ title: 'Video uploaded', description: `${res.filename} (${formatDuration(res.duration)})` });
    } catch (err: any) {
      setStep('idle');
      toast({ title: 'Upload failed', description: err.message, variant: 'destructive' });
    }
  }, [toast]);

  const handleTranscribe = useCallback(async () => {
    if (!workId) return;
    setStep('transcribing');
    setProgressPercent(20);
    setProgressMessage('Transcribing audio...');

    try {
      const res = await apiClient.getVideoTranslateSegments(workId, sourceLanguage);
      setSegments(res.segments);
      setStep('transcribed');
      setProgressPercent(100);
      setProgressMessage(`Transcription complete — ${res.segments.length} segments`);
      toast({ title: 'Transcription complete', description: `${res.segments.length} segments found` });
    } catch (err: any) {
      setStep('uploaded');
      toast({ title: 'Transcription failed', description: err.message, variant: 'destructive' });
    }
  }, [workId, sourceLanguage, toast]);

  const handleTranslate = useCallback(async () => {
    if (!workId) return;
    setStep('translating');
    setProgressPercent(40);
    setProgressMessage('Translating segments...');

    try {
      const res = await apiClient.translateVideoSegments(workId, sourceLanguage, targetLanguage);
      setTranslations(res.translations);
      setStep('translated');
      setProgressPercent(100);
      setProgressMessage('Translation complete — edit text below, then generate TTS');
      toast({ title: 'Translation complete' });
    } catch (err: any) {
      setStep('transcribed');
      toast({ title: 'Translation failed', description: err.message, variant: 'destructive' });
    }
  }, [workId, sourceLanguage, targetLanguage, toast]);

  const handleTranslationEdit = useCallback(async (index: number, text: string) => {
    if (!workId) return;
    setTranslations((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], translated: text };
      return next;
    });
    try {
      await apiClient.updateVideoTranslation(workId, index, text);
    } catch {
      // Silent fail
    }
  }, [workId]);

  const handleGenerate = useCallback(async () => {
    if (!workId) return;
    setStep('generating');
    setProgressPercent(60);
    setProgressMessage('Generating TTS and merging video...');
    setGenerateProgress(null);

    try {
      const sseUrl = apiClient.getVideoTranslateGenerateUrl(workId, targetLanguage, ttsEngine);
      const response = await fetch(sseUrl);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body?.getReader();
      if (!reader) throw new Error('No response body');

      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        let eventType = '';
        let eventData = '';

        for (const line of lines) {
          if (line.startsWith('event:')) {
            eventType = line.slice(6).trim();
          } else if (line.startsWith('data:')) {
            eventData = line.slice(5).trim();
          } else if (line === '' && eventType && eventData) {
            try {
              const data = JSON.parse(eventData);
              if (eventType === 'progress') {
                const pct = data.current && data.total
                  ? Math.round((data.current / data.total) * 40) + 60
                  : 80;
                setProgressPercent(pct);
                setProgressMessage(data.message || 'Processing...');
                if (data.current && data.total) {
                  setGenerateProgress({ current: data.current, total: data.total });
                }
              } else if (eventType === 'complete') {
                setResult(data);
                setStep('complete');
                setProgressPercent(100);
                setProgressMessage('Translation complete!');
                setGenerateProgress(null);
                toast({ title: 'Video translation complete!' });
              } else if (eventType === 'error') {
                throw new Error(data.error || 'Generation failed');
              }
            } catch (e: any) {
              if (e.message !== 'Generation failed' && !(e instanceof SyntaxError)) {
                throw e;
              }
            }
            eventType = '';
            eventData = '';
          }
        }
      }
    } catch (err: any) {
      if (err.name === 'AbortError') return;
      setStep('translated');
      setProgressPercent(0);
      setProgressMessage('');
      toast({ title: 'Generation failed', description: err.message, variant: 'destructive' });
    }
  }, [workId, targetLanguage, ttsEngine, toast]);

  const handleDownload = useCallback(() => {
    if (!workId) return;
    const url = apiClient.getVideoTranslateDownloadUrl(workId);
    const a = document.createElement('a');
    a.href = url;
    a.download = `translated_${filename}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }, [workId, filename]);

  const handleDelete = useCallback(async () => {
    if (!workId) return;
    try {
      await apiClient.deleteVideoTranslateWork(workId);
      setStep('idle');
      setWorkId(null);
      setFilename('');
      setDuration(0);
      setSegments([]);
      setTranslations([]);
      setResult(null);
      setProgressPercent(0);
      setProgressMessage('');
      setGenerateProgress(null);
      setTrackStates({});
      toast({ title: 'Work cleaned up' });
    } catch (err: any) {
      toast({ title: 'Cleanup failed', description: err.message, variant: 'destructive' });
    }
  }, [workId, toast]);

  // ── Timeline controls ───────────────────────────────────────────────

  const handleSeek = useCallback((time: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = time;
    }
    setCurrentTime(time);
  }, []);

  const handlePlayPause = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;
    if (video.paused) {
      video.play().catch(() => {});
    } else {
      video.pause();
    }
  }, []);

  const handleToggleTrackState = useCallback((trackId: string, key: 'locked' | 'muted' | 'solo' | 'visible') => {
    setTrackStates((prev) => ({
      ...prev,
      [trackId]: {
        ...prev[trackId],
        [key]: !prev[trackId]?.[key],
      },
    }));
  }, []);

  // ── Cleanup on unmount ───────────────────────────────────────────────
  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  // ── Derived state ────────────────────────────────────────────────────
  const isRunning = step === 'transcribing' || step === 'translating' || step === 'generating';
  const canTranscribe = step === 'uploaded';
  const canTranslate = step === 'transcribed';
  const canGenerate = step === 'translated';
  const canDownload = step === 'complete';

  // Timeline tracks
  const timelineTracks = workId
    ? [
        {
          id: 'video',
          label: filename || 'Video',
          type: 'video' as const,
          color: '#0ea5e9',
          progressColor: '#38bdf8',
        },
        {
          id: 'original',
          label: t('videoTranslate.original', 'Original Audio'),
          type: 'audio' as const,
          audioUrl: apiClient.getVideoTranslatePreviewUrl(workId, 'original'),
          color: '#eab308',
          progressColor: '#facc15',
        },
        ...(step === 'complete' || step === 'generating'
          ? [
              {
                id: 'translated',
                label: t('videoTranslate.translated', 'Translated Audio'),
                type: 'audio' as const,
                audioUrl: apiClient.getVideoTranslatePreviewUrl(workId, 'translated'),
                color: '#22c55e',
                progressColor: '#4ade80',
              },
            ]
          : []),
      ]
    : [];

  // ── Render ───────────────────────────────────────────────────────────
  return (
    <div className="h-full flex flex-col gap-0 overflow-hidden -mx-8">
      <input
        ref={fileInputRef}
        type="file"
        accept={VIDEO_MIME}
        onChange={handleFileSelect}
        className="hidden"
      />

      {/* ── Top toolbar ──────────────────────────────────────────────── */}
      <div className="shrink-0 px-6 pt-4 pb-3 border-b border-border">
        <div className="flex items-center gap-4 flex-wrap">
          {/* Upload button */}
          <Button
            variant="outline"
            size="sm"
            onClick={() => fileInputRef.current?.click()}
            disabled={isRunning}
          >
            <Upload className="h-4 w-4 mr-1.5" />
            {t('videoTranslate.upload', 'Upload Video')}
          </Button>

          {workId && (
            <Button
              variant="ghost"
              size="sm"
              onClick={handleDelete}
              disabled={isRunning}
            >
              <Trash2 className="h-4 w-4 mr-1.5" />
            </Button>
          )}

          {/* Language selectors */}
          <div className="flex items-center gap-2">
            <Label className="text-xs text-muted-foreground whitespace-nowrap">
              {t('videoTranslate.sourceLanguage', 'Source')}
            </Label>
            <select
              value={sourceLanguage}
              onChange={(e) => setSourceLanguage(e.target.value)}
              disabled={isRunning || step !== 'idle' && step !== 'uploaded'}
              className="h-8 px-2 rounded-md border border-border bg-background text-sm"
            >
              {SOURCE_LANGUAGES.map((l) => (
                <option key={l.value} value={l.value}>{l.label}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <Label className="text-xs text-muted-foreground whitespace-nowrap">
              {t('videoTranslate.targetLanguage', 'Target')}
            </Label>
            <select
              value={targetLanguage}
              onChange={(e) => setTargetLanguage(e.target.value)}
              disabled={isRunning}
              className="h-8 px-2 rounded-md border border-border bg-background text-sm"
            >
              {TARGET_LANGUAGES.map((l) => (
                <option key={l.value} value={l.value}>{l.label}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <Label className="text-xs text-muted-foreground whitespace-nowrap">
              {t('videoTranslate.ttsEngine', 'TTS')}
            </Label>
            <select
              value={ttsEngine}
              onChange={(e) => setTtsEngine(e.target.value)}
              disabled={isRunning}
              className="h-8 px-2 rounded-md border border-border bg-background text-sm"
            >
              {TTS_ENGINES.map((e) => (
                <option key={e.value} value={e.value}>{e.label}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* ── Main content area ────────────────────────────────────────── */}
      <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
        {step === 'idle' ? (
          /* ── Empty state ─────────────────────────────────────────── */
          <div className="flex-1 flex items-center justify-center">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="flex flex-col items-center gap-4 p-12 rounded-xl border-2 border-dashed border-border hover:border-accent/50 hover:bg-muted/20 transition-colors cursor-pointer"
            >
              <FileVideo className="h-12 w-12 text-muted-foreground/40" />
              <div className="text-center">
                <p className="text-sm text-muted-foreground">
                  {t('videoTranslate.empty', 'Upload a video to get started')}
                </p>
                <p className="text-xs text-muted-foreground/60 mt-1">
                  MP4, MKV, AVI, MOV, WebM
                </p>
              </div>
            </button>
          </div>
        ) : (
          <>
            {/* ── Upper area: Video preview + Segment editor ────────── */}
            <div className="flex-1 min-h-0 flex overflow-hidden">
              {/* Left: Video preview */}
              <div className="w-[380px] shrink-0 border-r border-border flex flex-col">
                {/* Video */}
                <div className="p-4">
                  <div className="rounded-lg overflow-hidden bg-black/50 aspect-video flex items-center justify-center">
                    {workId && (
                      <video
                        ref={videoRef}
                        controls
                        className="w-full h-full object-contain"
                        src={apiClient.getVideoTranslatePreviewUrl(workId, 'original')}
                      >
                        <track kind="captions" />
                      </video>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground mt-2 truncate">
                    {filename} {duration > 0 && `• ${formatDuration(duration)}`}
                  </p>
                </div>

                {/* Audio track players (compact) */}
                <div className="px-4 pb-4 space-y-3">
                  <AudioTrackPlayer
                    label={t('videoTranslate.original', 'Original Audio')}
                    url={workId ? apiClient.getVideoTranslatePreviewUrl(workId, 'original') : undefined}
                    disabled={!workId || step === 'transcribing'}
                  />
                  <AudioTrackPlayer
                    label={t('videoTranslate.translated', 'Translated Audio')}
                    url={workId && (step === 'complete' || step === 'generating')
                      ? apiClient.getVideoTranslatePreviewUrl(workId, 'translated')
                      : undefined}
                    disabled={!workId || (step !== 'complete' && step !== 'generating')}
                  />
                </div>
              </div>

              {/* Right: Transcript / Translation editor */}
              <div className="flex-1 min-w-0 flex flex-col">
                {segments.length > 0 || translations.length > 0 ? (
                  <SegmentEditor
                    segments={segments}
                    translations={translations}
                    onTranslationEdit={handleTranslationEdit}
                    readOnly={step !== 'translated'}
                  />
                ) : (
                  <div className="flex-1 flex items-center justify-center text-sm text-muted-foreground">
                    {isRunning ? (
                      <div className="flex items-center gap-2">
                        <Loader2 className="h-4 w-4 animate-spin" />
                        {progressMessage}
                      </div>
                    ) : step === 'uploaded' ? (
                      <div className="text-center">
                        <p>{t('videoTranslate.readyToTranscribe', 'Video ready. Click "Transcribe" to start.')}</p>
                      </div>
                    ) : null}
                  </div>
                )}
              </div>
            </div>

            {/* ── Timeline area ─────────────────────────────────────── */}
            <div className="shrink-0 border-t border-border" style={{ height: 220 }}>
              <VideoTranslateTimeline
                duration={duration}
                tracks={timelineTracks}
                currentTime={currentTime}
                isPlaying={isPlaying}
                onSeek={handleSeek}
                onPlayPause={handlePlayPause}
                trackStates={trackStates}
                onToggleTrackState={handleToggleTrackState}
                disabled={!workId}
              />
            </div>
          </>
        )}
      </div>

      {/* ── Bottom action bar ───────────────────────────────────────── */}
      <div className="shrink-0 px-6 py-3 border-t border-border bg-background/80 backdrop-blur-sm">
        <div className="flex items-center gap-4">
          {/* Step buttons */}
          {canTranscribe && (
            <Button size="sm" onClick={handleTranscribe}>
              <Play className="h-4 w-4 mr-1.5" />
              {t('videoTranslate.transcribe', 'Transcribe')}
            </Button>
          )}
          {canTranslate && (
            <Button size="sm" onClick={handleTranslate}>
              <Play className="h-4 w-4 mr-1.5" />
              {t('videoTranslate.translate', 'Translate')}
            </Button>
          )}
          {canGenerate && (
            <Button size="sm" onClick={handleGenerate}>
              <Play className="h-4 w-4 mr-1.5" />
              {t('videoTranslate.generate', 'Generate TTS')}
            </Button>
          )}
          {isRunning && (
            <Button size="sm" variant="outline" disabled>
              <Loader2 className="h-4 w-4 mr-1.5 animate-spin" />
              {t('videoTranslate.processing', 'Processing...')}
            </Button>
          )}
          {canDownload && (
            <Button size="sm" onClick={handleDownload}>
              <Download className="h-4 w-4 mr-1.5" />
              {t('videoTranslate.downloadVideo', 'Download')}
            </Button>
          )}

          {/* Progress */}
          <TranslationProgress
            percent={progressPercent}
            message={progressMessage}
            segmentProgress={generateProgress}
          />
        </div>
      </div>
    </div>
  );
}
