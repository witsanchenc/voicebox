import { useCallback, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/utils/cn';
import type { TranslationSegment, TranscriptSegment } from '@/lib/api/types';

interface SegmentEditorProps {
  segments: TranscriptSegment[];
  translations: TranslationSegment[];
  onTranslationEdit: (index: number, text: string) => void;
  readOnly: boolean;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function SegmentEditor({
  segments,
  translations,
  onTranslationEdit,
  readOnly,
}: SegmentEditorProps) {
  const { t } = useTranslation();
  const containerRef = useRef<HTMLDivElement>(null);

  // Use translations if available, otherwise fall back to segments
  const hasTranslations = translations.length > 0;
  const items = hasTranslations ? translations : segments;

  const handleBlur = useCallback(
    (index: number, e: React.FocusEvent<HTMLTextAreaElement>) => {
      if (readOnly) return;
      const newText = e.target.value;
      const oldText = hasTranslations
        ? translations[index]?.translated
        : segments[index]?.text;
      if (newText !== oldText) {
        onTranslationEdit(index, newText);
      }
    },
    [readOnly, hasTranslations, translations, segments, onTranslationEdit],
  );

  if (items.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center text-sm text-muted-foreground">
        {t('videoTranslate.noSegments', 'No segments to display')}
      </div>
    );
  }

  return (
    <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="shrink-0 px-6 py-2 border-b border-border bg-muted/20">
        <div className="flex items-center gap-6">
          <div className="flex-1">
            <p className="text-xs font-medium text-muted-foreground">
              {t('videoTranslate.transcript', 'Transcript')}
            </p>
          </div>
          {hasTranslations && (
            <div className="flex-1">
              <p className="text-xs font-medium text-muted-foreground">
                {t('videoTranslate.translation', 'Translation')}
                {!readOnly && (
                  <span className="ml-2 text-accent font-normal">
                    {t('videoTranslate.editHint', '(click to edit)')}
                  </span>
                )}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Segment list */}
      <div ref={containerRef} className="flex-1 overflow-y-auto px-6 py-2">
        {items.map((item, i) => {
          const original = hasTranslations
            ? (item as TranslationSegment).original
            : (item as TranscriptSegment).text;
          const translated = hasTranslations
            ? (item as TranslationSegment).translated
            : '';
          const startTime = item.start;

          return (
            <div
              key={i}
              className={cn(
                'flex gap-6 py-2 border-b border-border/50 last:border-0 group',
              )}
            >
              {/* Timestamp + original */}
              <div className="flex-1 min-w-0">
                <div className="flex items-start gap-2">
                  <span className="text-[10px] text-muted-foreground/60 tabular-nums mt-0.5 shrink-0 w-8">
                    {formatTime(startTime)}
                  </span>
                  <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap">
                    {original}
                  </p>
                </div>
              </div>

              {/* Translation */}
              {hasTranslations && (
                <div className="flex-1 min-w-0">
                  {readOnly ? (
                    <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap pl-2">
                      {translated}
                    </p>
                  ) : (
                    <textarea
                      defaultValue={translated}
                      onBlur={(e) => handleBlur(i, e)}
                      className={cn(
                        'w-full text-sm leading-relaxed bg-transparent border border-transparent rounded-md px-2 py-1',
                        'focus:border-accent/30 focus:bg-muted/20 focus:outline-none resize-none',
                        'text-foreground placeholder:text-muted-foreground/40',
                        'min-h-[2rem]',
                      )}
                      rows={Math.max(1, Math.ceil(translated.length / 40))}
                      placeholder={t('videoTranslate.addTranslation', 'Add translation...')}
                    />
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
