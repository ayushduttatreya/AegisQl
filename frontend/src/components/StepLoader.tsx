import { useEffect, useState } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { Loader2, CheckCircle2 } from "lucide-react";

export function StepLoader() {
  const steps = [
    "Generating query",
    "Validating safely",
    "Executing read-only",
    "Analyzing results",
  ];
  
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setActiveStep((prev) => (prev < steps.length - 1 ? prev + 1 : prev));
    }, 1500);
    return () => clearInterval(timer);
  }, [steps.length]);

  return (
    <div className="flex flex-col gap-6 p-2 w-full animate-in fade-in duration-300">
      <div className="flex items-center gap-3">
        <Loader2 className="w-5 h-5 text-primary animate-spin" />
        <div className="flex flex-col gap-1 w-full max-w-sm">
          {steps.map((step, idx) => {
            const isPast = idx < activeStep;
            const isCurrent = idx === activeStep;

            return (
              <div 
                key={step} 
                className={`flex items-center gap-2 text-sm transition-all duration-300 ${
                  isCurrent ? "text-foreground font-medium" : 
                  isPast ? "text-muted-foreground" : "text-muted opacity-40"
                }`}
              >
                {isPast ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                ) : isCurrent ? (
                  <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                ) : (
                  <span className="w-1.5 h-1.5 rounded-full bg-muted-foreground" />
                )}
                {step}
              </div>
            );
          })}
        </div>
      </div>
      
      {/* Premium Skeleton Layout */}
      <div className="space-y-4 max-w-2xl opacity-60">
        <Skeleton className="h-4 w-[250px]" />
        <Skeleton className="h-32 w-full rounded-md" />
        <div className="flex gap-2">
          <Skeleton className="h-4 w-[100px]" />
          <Skeleton className="h-4 w-[150px]" />
        </div>
      </div>
    </div>
  );
}
