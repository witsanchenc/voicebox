import { Loader2 } from 'lucide-react';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils/cn';

interface TranslationProgressProps {
  percent: number;
  message: string;
  segmentProgress?: { current: number; total: number } | null;
}

export function TranslationProgress({
  percent,
  message,
  segmentProgress,
}: TranslationProgressProps) {
  const isRunning = percent > 0 && percent < 100;
  const isComplete = percent >= 100;

  if (!message && !isRunning) return null;

  return (
    <div className="flex-1 flex items-center gap-3 min-w-0">
      <div className="flex-1 min-w-0">
        <Progress
          value={percent}
          className={cn(
            'h-1.5',
            isComplete && '[&>div]:bg-green-500',
          )}
        />
      </div>
      <div className="flex items-center gap-2 shrink-0">
        {isRunning && <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />}
        <span className="text-xs text-muted-foreground whitespace-nowrap">
          {segmentProgress
            ? `${segmentProgress.current}/${segmentProgress.total}`
            : message}
        </span>
      </div>
    </div>
  );
}
