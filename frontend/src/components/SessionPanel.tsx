import { History, RotateCcw } from 'lucide-react';
import type { SessionHistoryEntry } from '../types';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';

interface Props {
  sessionId: string;
  history: SessionHistoryEntry[];
  onNewSession: () => void;
  redisConnected: boolean;
}

export const SessionPanel: React.FC<Props> = ({ sessionId, history, onNewSession, redisConnected }) => {
  if (!redisConnected) return null;

  return (
    <Card className="h-full flex flex-col border shadow-sm">
      <CardHeader className="p-4 pb-0 shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-primary">
             <History className="w-4 h-4" />
             <CardTitle className="text-sm">Session Context</CardTitle>
          </div>
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={onNewSession} 
            title="Start New Session"
            className="h-7 w-7 text-muted-foreground hover:text-foreground"
          >
             <RotateCcw className="w-3.5 h-3.5" />
          </Button>
        </div>
        <CardDescription className="text-xs mt-1.5 line-clamp-1 font-mono" title={sessionId}>
          {sessionId ? `ID: ${sessionId.slice(0, 8)}...` : 'No active session'}
        </CardDescription>
        <Separator className="mt-3" />
      </CardHeader>
      
      <CardContent className="flex-1 p-0 overflow-y-auto custom-scrollbar">
        {history.length === 0 ? (
          <div className="p-6 text-center text-xs text-muted-foreground italic h-full flex items-center justify-center">
            No history yet. Subsequent queries will build upon this context.
          </div>
        ) : (
          <div className="p-4 space-y-4">
            {history.map((entry, idx) => (
              <div key={idx} className="relative pl-4 border-l border-border group last:border-l-transparent last:pb-0">
                <div className="absolute w-2 h-2 rounded-full bg-border -left-[4.5px] top-1.5 group-hover:bg-primary transition-colors" />
                <div className="flex flex-col gap-1.5">
                  <p className="text-sm font-medium text-foreground leading-snug break-words">
                    {entry.user_query}
                  </p>
                  {entry.validated_sql && (
                    <div className="text-[10px] font-mono text-muted-foreground bg-muted/40 p-2 rounded-md break-all border border-border/50 truncate" title={entry.validated_sql}>
                      {entry.validated_sql}
                    </div>
                  )}
                  {entry.tables_used.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-0.5">
                      {entry.tables_used.map((t, i) => (
                         <span key={i} className="text-[9px] uppercase tracking-wider text-muted-foreground font-semibold">
                           {t}{i < entry.tables_used.length - 1 ? ',' : ''}
                         </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
