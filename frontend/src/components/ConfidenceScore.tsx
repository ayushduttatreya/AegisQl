import { Activity } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';

interface Props {
  score: number;
  reasoning: string;
  isLoading?: boolean;
}

export const ConfidenceScore: React.FC<Props> = ({ score, reasoning, isLoading }) => {
  if (isLoading) {
    return (
      <Card className="border shadow-sm">
        <CardHeader className="p-4 pb-2 flex-row justify-between items-center">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-muted-foreground" />
            <Skeleton className="h-4 w-24" />
          </div>
        </CardHeader>
        <CardContent className="p-4 pt-2">
           <Skeleton className="h-8 w-16 mb-2 rounded-lg" />
           <Skeleton className="h-2 w-full rounded-full mb-4" />
           <div className="space-y-1">
             <Skeleton className="h-3 w-full" />
             <Skeleton className="h-3 w-[80%]" />
           </div>
        </CardContent>
      </Card>
    );
  }

  if (score === 0 && !reasoning) return null;

  let colorClass = 'text-red-500';
  let barColorClass = 'bg-red-500/20';
  let barFill = 'bg-red-500';

  if (score >= 70) {
    colorClass = 'text-emerald-500';
    barColorClass = 'bg-emerald-500/20';
    barFill = 'bg-emerald-500';
  } else if (score >= 40) {
    colorClass = 'text-amber-500';
    barColorClass = 'bg-amber-500/20';
    barFill = 'bg-amber-500';
  }

  return (
    <Card className="border shadow-sm">
      <CardHeader className="p-4 pb-0 flex-row justify-between items-center bg-muted/10 border-b border-border/50">
        <div className="flex items-center gap-2">
           <Activity className={`w-4 h-4 ${colorClass}`} />
           <CardTitle className="text-sm font-semibold tracking-wide uppercase text-foreground mb-1">Confidence</CardTitle>
        </div>
      </CardHeader>
      
      <CardContent className="p-4">
        <div className="flex items-end gap-2 mb-3">
          <span className={`text-4xl font-bold font-mono tracking-tighter ${colorClass}`}>
            {score}
          </span>
          <span className="text-muted-foreground text-sm font-medium mb-1">/ 100</span>
        </div>

        {/* Progress Bar */}
        <div className={`w-full h-1.5 rounded-full ${barColorClass} mb-4 overflow-hidden`}>
          <div 
            className={`h-full ${barFill} transition-all duration-1000 ease-out`}
            style={{ width: `${score}%` }}
          />
        </div>

        {/* Reasoning Text */}
        <div className="bg-muted/40 p-3 rounded-lg border border-border/50">
          <p className="text-xs text-muted-foreground leading-relaxed font-medium">
            {reasoning}
          </p>
        </div>
      </CardContent>
    </Card>
  );
};
