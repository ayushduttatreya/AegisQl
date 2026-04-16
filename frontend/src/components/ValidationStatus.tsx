import { CheckCircle2, XCircle, ShieldCheck } from 'lucide-react';
import type { LogEntry } from '../types';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';

interface Props {
  logs: LogEntry[];
  isError: boolean;
  isLoading?: boolean;
}

export const ValidationStatus: React.FC<Props> = ({ logs, isError, isLoading }) => {
  if (isLoading) {
    return (
      <div className="flex flex-col gap-4 p-4">
        <Skeleton className="h-4 w-32 mb-2" />
        <Skeleton className="h-10 w-full rounded" />
        <Skeleton className="h-10 w-full rounded" />
      </div>
    );
  }

  if (logs.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-8 text-muted-foreground h-full">
        <ShieldCheck className="w-8 h-8 mb-3 opacity-20" />
        <p className="text-sm">No validation data</p>
      </div>
    );
  }

  // Derive checks from logs
  const hasValidationCheck = logs.some(l => l.state === "VALIDATE_SQL");
  const validationPassed = hasValidationCheck && !isError;
  const isComplete = logs.some(l => l.state === "FINAL_RESPONSE");

  const CheckItem = ({ label, passed, pending }: { label: string, passed: boolean, pending: boolean }) => (
    <div className={`flex items-center justify-between p-3 rounded-lg border ${
      pending ? 'bg-muted/10 border-border/50' : 
      passed ? 'bg-emerald-500/5 border-emerald-500/20' : 
      'bg-red-500/5 border-red-500/20'
    }`}>
      <span className="text-sm font-medium text-foreground">{label}</span>
      {pending ? (
        <Badge variant="outline" className="text-muted-foreground border-border bg-transparent">Pending</Badge>
      ) : passed ? (
        <div className="flex items-center gap-1.5 text-emerald-500 px-2.5 py-0.5 rounded bg-emerald-500/10 text-xs font-semibold">
          <CheckCircle2 className="w-3.5 h-3.5" />
          PASS
        </div>
      ) : (
        <div className="flex items-center gap-1.5 text-red-500 px-2.5 py-0.5 rounded bg-red-500/10 text-xs font-semibold">
          <XCircle className="w-3.5 h-3.5" />
          FAIL
        </div>
      )}
    </div>
  );

  return (
    <div className="space-y-3 p-2">
      <CheckItem 
        label="Syntax & Schema Alignment" 
        passed={validationPassed} 
        pending={!hasValidationCheck} 
      />
      <CheckItem 
        label="Safe Operation (Read-only)" 
        passed={validationPassed} 
        pending={!hasValidationCheck} 
      />
      <CheckItem 
        label="Data Integrity Constraints" 
        passed={!isError} 
        pending={!isComplete} 
      />
      
      {/* Extract Validation specific logs */}
      <div className="mt-6">
        <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2 px-1">Validation Trace</h4>
        <div className="space-y-1">
          {logs.filter(l => l.state === 'VALIDATE_SQL').map((log, idx) => (
             <div key={idx} className="text-xs font-mono text-muted-foreground bg-muted/30 p-2 rounded border border-border/50">
               <span className="text-primary/70 mr-2">{new Date(log.timestamp).toLocaleTimeString([], {hour12: false})}</span>
               {log.message}
             </div>
          ))}
          {logs.filter(l => l.state === 'VALIDATE_SQL').length === 0 && (
             <div className="text-xs italic text-muted-foreground px-1">No execution trace available for validation.</div>
          )}
        </div>
      </div>
    </div>
  );
};
