import { useState, useRef, useEffect } from 'react';
import { Play, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';

interface Props {
  onSubmit: (query: string) => void;
  isLoading: boolean;
}

export const QueryInput: React.FC<Props> = ({ onSubmit, isLoading }) => {
  const [query, setQuery] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      // clamp max height
      const scrollHeight = textareaRef.current.scrollHeight;
      textareaRef.current.style.height = Math.min(scrollHeight, 120) + 'px';
    }
  }, [query]);

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (query.trim() && !isLoading) {
      onSubmit(query.trim());
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <form 
      onSubmit={handleSubmit} 
      className="relative flex items-end gap-2 bg-card border rounded-xl p-2 shadow-sm focus-within:ring-1 focus-within:ring-ring transition-shadow"
    >
      <div className="flex-1 relative">
        <Textarea
          ref={textareaRef}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your data..."
          className="min-h-[44px] h-[44px] w-full resize-none border-0 shadow-none focus-visible:ring-0 px-3 py-3 text-sm"
          disabled={isLoading}
          rows={1}
        />
      </div>
      
      <div className="shrink-0 mb-1 mr-1">
        <Button 
          type="submit" 
          disabled={isLoading || !query.trim()}
          size="sm"
          className="h-8 gap-1.5 transition-all w-24"
        >
          {isLoading ? (
            <>
              <Sparkles className="w-3.5 h-3.5 animate-pulse text-muted" />
              <span className="text-xs">Analyzing</span>
            </>
          ) : (
            <>
              <Play className="w-3.5 h-3.5" />
              <span className="text-xs">Run</span>
            </>
          )}
        </Button>
      </div>
    </form>
  );
};
