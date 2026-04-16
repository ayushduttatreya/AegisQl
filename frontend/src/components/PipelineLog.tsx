import { Fingerprint } from 'lucide-react';
import type { LogEntry } from '../types';
import { Skeleton } from '@/components/ui/skeleton';

interface Props {
  logs: LogEntry[];
  isLoading?: boolean;
}

export const PipelineLog: React.FC<Props> = ({ logs, isLoading }) => {
  if (isLoading) {
    return (
      <div className="flex flex-col gap-2 p-4">
        {[...Array(5)].map((_, i) => (
           <Skeleton key={i} className="h-6 w-full" />
        ))}
      </div>
    );
  }

  if (logs.length === 0) {
    return (
       <div className="flex flex-col items-center justify-center p-8 text-muted-foreground h-full">
         <Fingerprint className="w-8 h-8 mb-3 opacity-20" />
         <p className="text-sm">Execution trace will appear here</p>
       </div>
    );
  }

  return (
    <div className="space-y-1.5 p-2 font-mono text-xs">
      {logs.map((log, idx) => {
        const time = new Date(log.timestamp).toLocaleTimeString([], {
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          fractionalSecondDigits: 3,
        });

        const stateColor = log.state.includes('ERROR') || log.state.includes('FAIL') 
           ? 'text-red-400' 
           : 'text-indigo-400';

        return (
          <div 
            key={idx} 
            className="flex items-start gap-3 p-1.5 hover:bg-muted/50 rounded transition-colors"
          >
            <span className="text-muted-foreground/60 shrink-0 select-none">
              {time}
            </span>
            <div className="flex flex-col gap-0.5">
               <span className={`${stateColor} font-semibold uppercase text-[10px]`}>
                 [{log.state}]
               </span>
               <span className="text-slate-300 break-words leading-relaxed">
                 {log.message}
               </span>
            </div>
          </div>
        );
      })}
    </div>
  );
};
