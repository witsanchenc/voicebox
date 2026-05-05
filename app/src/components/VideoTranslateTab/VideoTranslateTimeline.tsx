/**
 * Multi-track timeline for video translation.
 * Shows video track, original audio, and translated audio with waveforms.
 * Similar to CapCut/剪映 timeline layout.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Eye,
  EyeOff,
  Lock,
  Music,
  Play,
  Pause,
  Volume2,
  VolumeX,
} from 'lucide-react';
import WaveSurfer from 'wavesurfer.js';
import { cn } from '@/lib/utils/cn';

/* ── Constants ─────────────────────────────────────────────────────────── */

const TRACK_HEIGHT = 56;
const LABEL_WIDTH = 160;
const RULER_HEIGHT = 32;
const MIN_ZOOM = 20; // px per second (zoomed out)
const MAX_ZOOM = 200; // px per second (zoomed in)
const DEFAULT_ZOOM = 40; // px per second

/* ── Helpers ───────────────────────────────────────────────────────────── */

function formatTimecode(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 10);
  return `${m}:${String(s).padStart(2, '0')}.${ms}`;
}

function generateTicks(duration: number, pxPerSec: number): { pos: number; label: string; major: boolean }[] {
  const ticks: { pos: number; label: string; major: boolean }[] = [];
  // Decide interval based on zoom
  let interval = 1; // 1 second
  if (pxPerSec < 30) interval = 5;
  if (pxPerSec < 15) interval = 10;
  if (pxPerSec < 8) interval = 30;
  if (pxPerSec < 4) interval = 60;

  for (let t = 0; t <= duration; t += interval) {
    const major = t % (interval * 5 === 0 ? interval * 5 : interval) === 0 || t === 0;
    ticks.push({
      pos: t * pxPerSec,
      label: formatTimecode(t),
      major: major || interval >= 10,
    });
  }
  return ticks;
}

/* ── Track control buttons ─────────────────────────────────────────────── */

function TrackControl({
  icon: Icon,
  active,
  onClick,
  disabled,
  title,
}: {
  icon: typeof Play;
  active?: boolean;
  onClick?: () => void;
  disabled?: boolean;
  title?: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      title={title}
      className={cn(
        'h-6 w-6 rounded flex items-center justify-center shrink-0 transition-colors',
        active
          ? 'text-accent bg-accent/10'
          : 'text-muted-foreground/60 hover:text-muted-foreground hover:bg-muted/40',
        disabled && 'opacity-30 cursor-not-allowed',
      )}
    >
      <Icon className="h-3.5 w-3.5" />
    </button>
  );
}

/* ── Waveform Track ────────────────────────────────────────────────────── */

function WaveformTrack({
  audioUrl,
  duration,
  pxPerSec,
  color,
  progressColor,
  currentTime,
  onSeek,
  disabled,
}: {
  audioUrl?: string;
  duration: number;
  pxPerSec: number;
  color: string;
  progressColor: string;
  currentTime: number;
  onSeek: (time: number) => void;
  disabled?: boolean;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wavesurferRef = useRef<WaveSurfer | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!containerRef.current || !audioUrl || disabled) return;

    const ws = WaveSurfer.create({
      container: containerRef.current,
      url: audioUrl,
      waveColor: color,
      progressColor,
      cursorWidth: 0,
      height: TRACK_HEIGHT - 12,
      normalize: true,
      backend: 'WebAudio',
      interact: false, // We handle seeking ourselves
    });

    ws.on('ready', () => setReady(true));
    wavesurferRef.current = ws;

    return () => {
      ws.destroy();
      wavesurferRef.current = null;
      setReady(false);
    };
  }, [audioUrl, color, progressColor, disabled]);

  // Sync playhead position
  useEffect(() => {
    if (!wavesurferRef.current || !ready) return;
    // We don't call seekTo here to avoid feedback loops
    // The progress is shown via CSS overlay
  }, [currentTime, ready]);

  const handleClick = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      if (!containerRef.current || duration <= 0) return;
      const rect = containerRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left + (containerRef.current.scrollLeft || 0);
      const time = Math.max(0, Math.min(duration, x / pxPerSec));
      onSeek(time);
    },
    [duration, pxPerSec, onSeek],
  );

  return (
    <div
      ref={containerRef}
      onClick={handleClick}
      className={cn(
        'flex-1 h-full overflow-hidden cursor-pointer relative',
        disabled && 'opacity-30 pointer-events-none',
      )}
    />
  );
}

/* ── Timeline Track Row ────────────────────────────────────────────────── */



/* ── Main Timeline ─────────────────────────────────────────────────────── */

export interface TimelineTrack {
  id: string;
  label: string;
  type: 'video' | 'audio';
  audioUrl?: string;
  color: string;
  progressColor: string;
}

export interface VideoTranslateTimelineProps {
  duration: number;
  tracks: TimelineTrack[];
  currentTime: number;
  isPlaying: boolean;
  onSeek: (time: number) => void;
  onPlayPause: () => void;
  trackStates: Record<string, { locked?: boolean; muted?: boolean; solo?: boolean; visible?: boolean }>;
  onToggleTrackState: (trackId: string, key: 'locked' | 'muted' | 'solo' | 'visible') => void;
  disabled?: boolean;
}

export function VideoTranslateTimeline({
  duration,
  tracks,
  currentTime,
  isPlaying,
  onSeek,
  onPlayPause,
  trackStates,
  onToggleTrackState,
  disabled,
}: VideoTranslateTimelineProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [pxPerSec, setPxPerSec] = useState(DEFAULT_ZOOM);

  const timelineWidth = Math.max(duration * pxPerSec, 800);
  const playheadX = currentTime * pxPerSec;

  // Generate ruler ticks
  const ticks = generateTicks(duration, pxPerSec);

  // Auto-scroll to follow playhead
  useEffect(() => {
    if (!scrollRef.current) return;
    const container = scrollRef.current;
    const viewLeft = container.scrollLeft;
    const viewRight = viewLeft + container.clientWidth;
    // If playhead is near the right edge, scroll to follow
    if (playheadX > viewRight - 100) {
      container.scrollLeft = playheadX - 100;
    } else if (playheadX < viewLeft) {
      container.scrollLeft = playheadX - 50;
    }
  }, [playheadX]);



  const handleWheel = useCallback(
    (e: React.WheelEvent) => {
      if (e.ctrlKey || e.metaKey) {
        e.preventDefault();
        setPxPerSec((prev) => {
          const delta = e.deltaY > 0 ? -10 : 10;
          return Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, prev + delta));
        });
      }
    },
    [],
  );

  // Zoom slider
  const zoomPercent = ((pxPerSec - MIN_ZOOM) / (MAX_ZOOM - MIN_ZOOM)) * 100;

  return (
    <div className="flex flex-col h-full bg-background border-t border-border" onWheel={handleWheel}>
      {/* Zoom control */}
      <div className="shrink-0 h-7 flex items-center gap-2 px-2 border-b border-border/50 bg-muted/20">
        <span className="text-[10px] text-muted-foreground">🔍</span>
        <input
          type="range"
          min={0}
          max={100}
          value={zoomPercent}
          onChange={(e) => {
            const pct = parseInt(e.target.value, 10);
            setPxPerSec(MIN_ZOOM + (pct / 100) * (MAX_ZOOM - MIN_ZOOM));
          }}
          className="w-24 h-1 accent-accent"
        />
        <span className="text-[10px] text-muted-foreground tabular-nums w-12">
          {pxPerSec.toFixed(0)}px/s
        </span>
        <div className="flex-1" />
        {/* Play/pause button */}
        <button
          type="button"
          onClick={onPlayPause}
          disabled={disabled}
          className="h-5 w-5 rounded flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-muted/40 disabled:opacity-30"
        >
          {isPlaying ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3 ml-0.5" />}
        </button>
        <span className="text-[10px] text-muted-foreground tabular-nums">
          {formatTimecode(currentTime)} / {formatTimecode(duration)}
        </span>
      </div>

      {/* Scrollable area */}
      <div className="flex-1 min-h-0 flex overflow-hidden">
        {/* Track labels (fixed) */}
        <div className="shrink-0" style={{ width: LABEL_WIDTH }}>
          {/* Ruler spacer */}
          <div className="border-b border-border/50" style={{ height: RULER_HEIGHT }} />
          {/* Track labels */}
          {tracks.map((track) => {
            const state = trackStates[track.id] || {};
            return (
              <div
                key={track.id}
                className="border-r border-b border-border/50 flex flex-col justify-center gap-1 px-2 bg-background"
                style={{ height: TRACK_HEIGHT }}
              >
                <div className="flex items-center gap-1.5">
                  {track.type === 'video' ? (
                    <span className="text-xs">🎬</span>
                  ) : (
                    <Music className="h-3.5 w-3.5 shrink-0" style={{ color: track.color }} />
                  )}
                  <span className="text-xs font-medium truncate">{track.label}</span>
                </div>
                <div className="flex items-center gap-0.5">
                  <TrackControl
                    icon={Lock}
                    active={state.locked}
                    onClick={() => onToggleTrackState(track.id, 'locked')}
                    disabled={disabled}
                    title="Lock"
                  />
                  {track.type === 'audio' && (
                    <>
                      <TrackControl
                        icon={state.muted ? VolumeX : Volume2}
                        active={state.muted}
                        onClick={() => onToggleTrackState(track.id, 'muted')}
                        disabled={disabled}
                        title="Mute"
                      />
                      <TrackControl
                        icon={Play}
                        active={state.solo}
                        onClick={() => onToggleTrackState(track.id, 'solo')}
                        disabled={disabled}
                        title="Solo"
                      />
                    </>
                  )}
                  {track.type === 'video' && (
                    <TrackControl
                      icon={state.visible === false ? EyeOff : Eye}
                      active={state.visible === false}
                      onClick={() => onToggleTrackState(track.id, 'visible')}
                      disabled={disabled}
                      title="Hide"
                    />
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Scrollable timeline content */}
        <div
          ref={scrollRef}
          className="flex-1 min-w-0 overflow-x-auto overflow-y-hidden"
        >
          <div style={{ width: timelineWidth, position: 'relative' }}>
            {/* Time ruler */}
            <div
              className="relative border-b border-border/50 bg-muted/10"
              style={{ height: RULER_HEIGHT, width: timelineWidth }}
            >
              {ticks.map((tick, i) => (
                <div
                  key={i}
                  className="absolute top-0"
                  style={{ left: tick.pos }}
                >
                  <div
                    className={cn(
                      'w-px',
                      tick.major ? 'h-3 bg-muted-foreground/40' : 'h-2 bg-muted-foreground/20',
                    )}
                  />
                  {tick.major && (
                    <span className="absolute top-1 left-1 text-[9px] text-muted-foreground/60 tabular-nums whitespace-nowrap">
                      {tick.label}
                    </span>
                  )}
                </div>
              ))}
            </div>

            {/* Track contents */}
            {tracks.map((track) => (
              <div
                key={track.id}
                className="relative border-b border-border/50 bg-muted/10"
                style={{ height: TRACK_HEIGHT, width: timelineWidth }}
              >
                {track.type === 'audio' && track.audioUrl ? (
                  <WaveformTrack
                    audioUrl={track.audioUrl}
                    duration={duration}
                    pxPerSec={pxPerSec}
                    color={track.color}
                    progressColor={track.progressColor}
                    currentTime={currentTime}
                    onSeek={onSeek}
                    disabled={disabled}
                  />
                ) : (
                  /* Video track: show a solid colored bar */
                  <div
                    className="absolute inset-y-2 left-0 right-0 rounded-sm overflow-hidden"
                    style={{
                      background: `linear-gradient(90deg, ${track.color}22, ${track.color}44)`,
                      border: `1px solid ${track.color}33`,
                    }}
                  >
                    {/* Video thumbnails placeholder - diagonal stripes */}
                    <div
                      className="w-full h-full opacity-20"
                      style={{
                        backgroundImage: `repeating-linear-gradient(45deg, ${track.color}11, ${track.color}11 10px, ${track.color}22 10px, ${track.color}22 20px)`,
                      }}
                    />
                    <div className="absolute inset-0 flex items-center px-3">
                      <span className="text-xs text-foreground/60 font-medium truncate">
                        🎬 Video Track
                      </span>
                    </div>
                  </div>
                )}

                {/* Playhead indicator on tracks */}
                <div
                  className="absolute top-0 bottom-0 w-px bg-red-500/80 pointer-events-none"
                  style={{ left: playheadX }}
                />
              </div>
            ))}

            {/* Playhead overlay (full height) */}
            <div
              className="absolute top-0 bottom-0 pointer-events-none z-10"
              style={{ left: playheadX }}
            >
              {/* Playhead top handle */}
              <div
                className="absolute -top-1 -translate-x-1/2 w-3 h-3 bg-red-500 rounded-sm cursor-pointer pointer-events-auto"
                style={{ clipPath: 'polygon(0 0, 100% 0, 50% 100%)' }}
                onMouseDown={(e) => {
                  if (disabled) return;
                  e.preventDefault();
                  const startX = e.clientX;
                  const startTime = currentTime;
                  const onMove = (ev: MouseEvent) => {
                    const dx = ev.clientX - startX;
                    const newTime = Math.max(
                      0,
                      Math.min(duration, startTime + dx / pxPerSec),
                    );
                    onSeek(newTime);
                  };
                  const onUp = () => {
                    window.removeEventListener('mousemove', onMove);
                    window.removeEventListener('mouseup', onUp);
                  };
                  window.addEventListener('mousemove', onMove);
                  window.addEventListener('mouseup', onUp);
                }}
              />
              {/* Playhead line */}
              <div className="w-px h-full bg-red-500" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
