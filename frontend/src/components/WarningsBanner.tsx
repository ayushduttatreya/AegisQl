import { AlertTriangle, XOctagon } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';

interface Props {
  warnings: string[];
  isError: boolean;
  errorMessage: string;
}

export const WarningsBanner: React.FC<Props> = ({ warnings, isError, errorMessage }) => {
  if (!isError && warnings.length === 0) return null;

  return (
    <Card className={`border shadow-sm overflow-hidden ${
      isError 
        ? 'bg-red-500/10 border-red-500/20 text-red-400' 
        : 'bg-amber-500/10 border-amber-500/20 text-amber-500'
    }`}>
      <CardContent className="p-4 flex items-start gap-3">
        {isError ? (
          <XOctagon className="w-5 h-5 shrink-0 mt-0.5 text-red-500" />
        ) : (
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-amber-500" />
        )}
        
        <div className="flex flex-col gap-2 w-full">
          {isError && errorMessage && (
            <div>
              <h4 className="text-sm font-bold uppercase tracking-wider text-red-500/80 mb-1">Pipeline Failed</h4>
              <p className="text-sm text-red-400/90 leading-relaxed font-mono whitespace-pre-wrap break-words">{errorMessage}</p>
            </div>
          )}
          
          {warnings.length > 0 && (
            <div>
              {!isError && <h4 className="text-sm font-bold uppercase tracking-wider text-amber-500/80 mb-1">System Warnings</h4>}
              <ul className="list-disc list-inside space-y-1">
                {warnings.map((w, i) => (
                  <li key={i} className={`text-sm ${isError ? 'text-red-400/80' : 'text-amber-500/90'} leading-relaxed`}>
                    {w}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};
