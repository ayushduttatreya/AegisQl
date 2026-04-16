import { Terminal, Copy, Check } from 'lucide-react';
import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';

interface Props {
  generatedSql: string;
  validatedSql: string;
  isLoading?: boolean;
}

export const SQLPanel: React.FC<Props> = ({ generatedSql, validatedSql, isLoading }) => {
  const [copiedRaw, setCopiedRaw] = useState(false);
  const [copiedVal, setCopiedVal] = useState(false);

  const copyToClipboard = (text: string, isRaw: boolean) => {
    navigator.clipboard.writeText(text);
    if (isRaw) {
      setCopiedRaw(true);
      setTimeout(() => setCopiedRaw(false), 2000);
    } else {
      setCopiedVal(true);
      setTimeout(() => setCopiedVal(false), 2000);
    }
  };

  if (isLoading) {
    return (
      <div className="flex flex-col gap-4 h-full p-2">
        <div className="flex items-center gap-2 mb-2">
          <Skeleton className="w-4 h-4 rounded" />
          <Skeleton className="h-4 w-32" />
        </div>
        <Skeleton className="h-24 w-full rounded-md" />
        <Skeleton className="h-24 w-full rounded-md" />
      </div>
    );
  }

  if (!generatedSql && !validatedSql) {
    return (
      <div className="flex flex-col items-center justify-center p-8 text-muted-foreground h-full">
        <Terminal className="w-8 h-8 mb-3 opacity-20" />
        <p className="text-sm">No SQL generated yet</p>
      </div>
    );
  }

  const CodeBlock = ({ title, code, isRaw, copied, onCopy }: any) => {
    if (!code) return null;
    return (
      <div className="flex flex-col border border-border rounded-lg overflow-hidden bg-[#0d0d12]">
        <div className="bg-muted/30 border-b border-border/50 px-3 py-1.5 flex items-center justify-between">
          <span className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">{title}</span>
          <Button 
            variant="ghost" 
            size="icon" 
            className="w-6 h-6 hover:bg-muted text-muted-foreground hover:text-foreground"
            onClick={() => onCopy(code, isRaw)}
            title="Copy SQL"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
          </Button>
        </div>
        <ScrollArea className="flex-1 max-h-[300px] w-full p-3 custom-scrollbar">
          <pre className="font-mono text-xs leading-relaxed text-slate-300">
            <code>{code}</code>
          </pre>
        </ScrollArea>
      </div>
    );
  };

  return (
    <div className="flex flex-col gap-4 h-full">
      <CodeBlock 
        title="Final Validated SQL" 
        code={validatedSql} 
        isRaw={false} 
        copied={copiedVal} 
        onCopy={copyToClipboard} 
      />
      {generatedSql !== validatedSql && (
        <CodeBlock 
          title="Original Generated SQL (Pre-Validation)" 
          code={generatedSql} 
          isRaw={true} 
          copied={copiedRaw} 
          onCopy={copyToClipboard} 
        />
      )}
    </div>
  );
};
