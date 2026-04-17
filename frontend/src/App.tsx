import { useState, useEffect, useCallback } from 'react';
import { Shield, Server } from 'lucide-react';
import { submitQuery, checkHealth } from './api';
import type { RoutedQueryResponse, HealthResponse } from './types';

import { TooltipProvider } from '@/components/ui/tooltip';
import { QueryInput } from './components/QueryInput';
import { WarningsBanner } from './components/WarningsBanner';
import { SQLPanel } from './components/SQLPanel';
import { ValidationStatus } from './components/ValidationStatus';
import { ResultsTable } from './components/ResultsTable';
import { InsightsPanel } from './components/InsightsPanel';
import { ConfidenceScore } from './components/ConfidenceScore';
import { PipelineLog } from './components/PipelineLog';
import { SessionPanel } from './components/SessionPanel';

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";

const SESSION_KEY = "aegisql_session_id";

function App() {
  const [response, setResponse] = useState<RoutedQueryResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [sessionId, setSessionId] = useState<string>(() => {
    return localStorage.getItem(SESSION_KEY) || "";
  });

  useEffect(() => {
    if (sessionId) {
      localStorage.setItem(SESSION_KEY, sessionId);
    } else {
      localStorage.removeItem(SESSION_KEY);
    }
  }, [sessionId]);

  useEffect(() => {
    checkHealth()
      .then((data) => setHealthData(data))
      .catch((e) => {
        console.error("Backend health check failed:", e);
        setHealthData(null);
      });
  }, []);

  const handleQuery = async (query: string) => {
    setIsLoading(true);
    try {
      const res = await submitQuery(query, sessionId || null);
      setResponse(res);
      if (res.type === "data" && res.data?.session_id) {
        setSessionId(res.data.session_id);
      }
    } catch (err: any) {
      setResponse({
        type: "data",
        message: err.message || "Failed to connect to backend",
        data: {
          query: query,
          generated_sql: "",
          validated_sql: "",
          result: { columns: [], rows: [], row_count: 0 },
          insight: "",
          confidence_score: 0,
          confidence_reason: "",
          warnings: [],
          logs: [],
          is_error: true,
          error_message: err.message || "Failed to connect to backend",
          session_id: sessionId,
          session_history: [],
        }
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewSession = useCallback(() => {
    setSessionId("");
    setResponse(null);
    localStorage.removeItem(SESSION_KEY);
  }, []);

  const isHealthy = healthData !== null && healthData.status === "healthy";
  const redisConnected = healthData?.redis_connected ?? false;

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-background text-foreground font-sans dark custom-scrollbar">
        {/* Top Navigation */}
        <header className="sticky top-0 z-40 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <div className="container mx-auto max-w-[1400px] h-14 flex items-center justify-between px-4 sm:px-6">
            <div className="flex items-center gap-2">
              <Shield className="w-5 h-5 text-primary" />
              <h1 className="font-semibold text-sm tracking-tight text-primary">
                AegisQL
              </h1>
              <span className="text-muted-foreground text-xs font-normal border-l border-border pl-2 ml-2">
                Avengers Protocol
              </span>
            </div>
            
            <div className="flex items-center gap-3">
              {redisConnected && (
                <Badge variant="outline" className="text-[10px] font-medium tracking-wide font-mono px-2 py-0 h-5 text-muted-foreground border-border bg-muted/50 rounded-full">
                  SESSION MEMORY
                </Badge>
              )}
              <div className="flex items-center gap-2 text-xs font-medium">
                <Server className="w-4 h-4 text-muted-foreground" />
                {healthData === null ? (
                  <span className="text-muted-foreground">Checking</span>
                ) : isHealthy ? (
                  <span className="text-emerald-500 flex items-center gap-2">
                    <span className="relative flex h-2 w-2">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-500 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                    </span>
                    Online
                  </span>
                ) : (
                  <span className="text-destructive font-semibold">Offline</span>
                )}
              </div>
            </div>
          </div>
        </header>

        {/* Dashboard Grid layout */}
        <main className="container mx-auto max-w-[1400px] px-4 sm:px-6 py-6 h-[calc(100vh-3.5rem)] flex flex-col lg:flex-row gap-6">
          
          {/* Left Sidebar: Session Memory */}
          <aside className="w-full lg:w-72 shrink-0 flex flex-col gap-4">
            <SessionPanel
              sessionId={sessionId}
              history={response?.type === "data" && response.data?.session_history ? response.data.session_history : []}
              onNewSession={handleNewSession}
              redisConnected={redisConnected}
            />
          </aside>

          {/* Main Area */}
          <div className="flex-1 min-w-0 flex flex-col gap-4">
            
            <QueryInput onSubmit={handleQuery} isLoading={isLoading} />

            {/* If NO response yet and NOT loading, show an empty state placeholder */}
            {!response && !isLoading && (
              <div className="flex-1 rounded-lg border border-dashed border-border flex flex-col items-center justify-center text-muted-foreground p-8 text-sm">
                <Shield className="w-10 h-10 text-muted mb-4" />
                <p>Welcome to AegisQL. Type a natural language analytical query above to begin.</p>
                <p className="text-xs mt-2 opacity-60">Example: "What are the top 5 customers by spending?"</p>
              </div>
            )}

            {/* Analysis UI */}
            {isLoading && (
               <div className="flex-1 flex items-center justify-center text-muted-foreground p-8 text-sm">
                 Loading analysis...
               </div>
            )}

            {response && !isLoading && response.type === "casual" && (
              <div className="flex-1 rounded-lg border border-border flex flex-col items-center justify-center p-8 bg-card shadow-sm text-center">
                <Shield className="w-12 h-12 text-primary mb-4" />
                <h2 className="text-xl font-semibold mb-2 text-foreground">Hello there!</h2>
                <p className="text-muted-foreground max-w-lg">{response.message}</p>
              </div>
            )}

            {response && !isLoading && response.type === "meta" && (
              <div className="flex-1 rounded-lg border border-border flex flex-col p-8 bg-card shadow-sm">
                <Shield className="w-8 h-8 text-primary mb-4" />
                <h2 className="text-xl font-semibold mb-2 text-foreground">Database Schema</h2>
                <p className="text-muted-foreground mb-6">{response.message}</p>
                <div className="flex flex-wrap gap-2">
                  {response.data?.tables?.map((table: string) => (
                    <Badge key={table} variant="secondary" className="px-3 py-1 font-mono text-sm shadow-sm">{table}</Badge>
                  ))}
                </div>
              </div>
            )}

            {response && !isLoading && response.type === "data" && (
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 flex-1 min-h-0">
                
                {/* Left massive section with Tabs */}
                <div className="xl:col-span-2 flex flex-col min-h-0 border rounded-lg bg-card text-card-foreground shadow-sm">
                  <Tabs defaultValue="results" className="flex-1 flex flex-col min-h-0">
                    <div className="border-b px-2 py-2 flex items-center bg-muted/20">
                       <TabsList className="h-8 bg-transparent p-0 gap-2">
                         <TabsTrigger value="results" className="data-[state=active]:bg-background text-xs px-3 shadow-none">Results</TabsTrigger>
                         <TabsTrigger value="sql" className="data-[state=active]:bg-background text-xs px-3 shadow-none">SQL Details</TabsTrigger>
                         <TabsTrigger value="validation" className="data-[state=active]:bg-background text-xs px-3 shadow-none">Validation</TabsTrigger>
                         <TabsTrigger value="logs" className="data-[state=active]:bg-background text-xs px-3 shadow-none">Logs</TabsTrigger>
                       </TabsList>
                    </div>

                    <div className="flex-1 min-h-0 overflow-hidden relative">
                      <TabsContent value="results" className="absolute inset-0 mt-0 data-[state=active]:flex flex-col">
                        <ResultsTable data={response.data?.result || null} isLoading={isLoading} />
                      </TabsContent>
                      
                      <TabsContent value="sql" className="absolute inset-0 mt-0 p-4 data-[state=active]:flex flex-col overflow-y-auto custom-scrollbar">
                        <SQLPanel 
                          generatedSql={response.data?.generated_sql || ""} 
                          validatedSql={response.data?.validated_sql || ""} 
                          isLoading={isLoading}
                        />
                      </TabsContent>

                      <TabsContent value="validation" className="absolute inset-0 mt-0 p-4 data-[state=active]:block overflow-y-auto custom-scrollbar">
                        <ValidationStatus 
                          logs={response.data?.logs || []} 
                          isError={response.data?.is_error || false}
                          isLoading={isLoading}
                        />
                      </TabsContent>

                      <TabsContent value="logs" className="absolute inset-0 mt-0 p-4 data-[state=active]:block overflow-y-auto custom-scrollbar">
                        <PipelineLog logs={response.data?.logs || []} isLoading={isLoading} />
                      </TabsContent>
                    </div>
                  </Tabs>
                </div>

                {/* Right fixed-width section */}
                <div className="flex flex-col gap-6 overflow-y-auto custom-scrollbar pb-6 pr-1">
                  {response.data?.is_error || (response.data?.warnings && response.data.warnings.length > 0) ? (
                    <WarningsBanner 
                      warnings={response.data?.warnings || []} 
                      isError={response.data?.is_error || false} 
                      errorMessage={response.data?.error_message || ""} 
                    />
                  ) : null}

                  <ConfidenceScore 
                    score={response.data?.confidence_score || 0} 
                    reasoning={response.data?.confidence_reason || ""} 
                    isLoading={isLoading}
                  />

                  <InsightsPanel 
                    insight={response.data?.insight || ""} 
                    isLoading={isLoading}
                  />
                </div>

              </div>
            )}
          </div>
        </main>
      </div>
    </TooltipProvider>
  );
}

export default App;
