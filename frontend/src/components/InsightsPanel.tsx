import { Lightbulb } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';

interface Props {
  insight: string;
  isLoading?: boolean;
}

export const InsightsPanel: React.FC<Props> = ({ insight, isLoading }) => {
  if (isLoading) {
    return (
      <Card className="border shadow-sm">
        <CardHeader className="p-4 pb-2">
          <div className="flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-muted-foreground" />
            <Skeleton className="h-4 w-24" />
          </div>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          <div className="space-y-2">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-[90%]" />
            <Skeleton className="h-4 w-[75%]" />
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!insight) return null;

  return (
    <Card className="border shadow-sm bg-[#0d0d12] relative overflow-hidden group">
      <div className="absolute top-0 right-0 p-4 opacity-5 pointer-events-none group-hover:opacity-10 transition-opacity">
        <Lightbulb className="w-24 h-24 text-amber-500" />
      </div>
      <CardHeader className="p-4 pb-2 z-10 relative">
        <div className="flex items-center gap-2 text-amber-500">
           <Lightbulb className="w-4 h-4" />
           <CardTitle className="text-sm font-semibold tracking-wide uppercase text-foreground">AI Insight</CardTitle>
        </div>
      </CardHeader>
      <CardContent className="p-4 pt-2 z-10 relative">
        <p className="text-sm text-slate-300 leading-relaxed font-medium">
          {insight}
        </p>
      </CardContent>
    </Card>
  );
};
