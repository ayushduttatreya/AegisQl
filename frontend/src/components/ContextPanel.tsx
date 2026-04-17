import { AlertTriangle, Lightbulb, Target } from "lucide-react";
import type { ChatMessage } from "../types";
import { ConfidenceScore } from "./ConfidenceScore";

interface ContextPanelProps {
  lastMessage: ChatMessage | null;
}

export function ContextPanel({ lastMessage }: ContextPanelProps) {
  if (!lastMessage || lastMessage.status !== "done" || lastMessage.responsePayload?.type !== "data") {
    return (
      <div className="flex flex-col h-full items-center justify-center text-muted-foreground/50 border border-dashed rounded-xl p-6 text-sm text-center">
        <Target className="w-8 h-8 mb-3 opacity-20" />
        <p>No active data context.</p>
        <p className="text-xs opacity-60 mt-1">Submit a query to see analytics metadata.</p>
      </div>
    );
  }

  const payload = lastMessage.responsePayload.data;
  if (!payload || payload.is_error) return null;

  const hasWarnings = payload.warnings && payload.warnings.length > 0;

  return (
    <div className="flex flex-col gap-6 animate-in fade-in slide-in-from-right-4 duration-300">
      
      {/* Confidence Score Block */}
      <div className="flex flex-col gap-3">
        <h3 className="text-sm font-semibold tracking-tight text-foreground flex items-center gap-2">
          <Target className="w-4 h-4 text-primary" />
          Reliability Context
        </h3>
        <ConfidenceScore score={payload.confidence_score} reasoning={payload.confidence_reason} />
      </div>

      {hasWarnings && (
        <div className="flex flex-col gap-3">
          <h3 className="text-sm font-semibold tracking-tight text-foreground flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-500" />
            Execution Warnings
          </h3>
          <div className="bg-amber-500/10 border border-amber-500/20 rounded-lg p-3 space-y-2">
            {payload.warnings.map((warn: string, i: number) => (
              <p key={i} className="text-xs text-amber-500/90 leading-relaxed flex items-start gap-1.5">
                <span className="shrink-0 mt-0.5">•</span>
                <span>{warn}</span>
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Snapshot Metrics if analysis trends available */}
      {payload.analysis && Object.keys(payload.analysis).length > 0 && (
        <div className="flex flex-col gap-3">
          <h3 className="text-sm font-semibold tracking-tight text-foreground flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-emerald-500" />
            Analysis Vectors
          </h3>
          <div className="bg-muted/30 border rounded-lg p-3 space-y-2">
            {Object.keys(payload.analysis).map((key, i) => (
              <div key={i} className="flex justify-between items-center">
                <span className="text-xs text-muted-foreground uppercase">{key}</span>
                <span className="text-xs font-mono font-medium text-foreground">
                  {payload.analysis?.[key]?.row_count || 0} nodes
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

    </div>
  );
}
