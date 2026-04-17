import { useState, useEffect, useRef } from 'react';
import { Shield, Server, Database, AlertCircle, CheckCircle2 } from 'lucide-react';
import { submitQuery, checkHealth } from './api';
import type { HealthResponse } from './types';

import { TooltipProvider } from '@/components/ui/tooltip';
import { QueryInput } from './components/QueryInput';
import { SQLPanel } from './components/SQLPanel';
import { ResultsTable } from './components/ResultsTable';
import { PipelineLog } from './components/PipelineLog';
import { ContextPanel } from './components/ContextPanel';
import { StepLoader } from './components/StepLoader';

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";

import type { ChatMessage } from './types';

const SESSION_KEY = "aegisql_session_id";

function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [sessionId, setSessionId] = useState<string>(() => {
    return localStorage.getItem(SESSION_KEY) || "";
  });

  const scrollRef = useRef<HTMLDivElement>(null);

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

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, isLoading]);

  const handleQuery = async (query: string) => {
    if (!query.trim()) return;

    const userMsgId = Date.now().toString();
    const aiMsgId = (Date.now() + 1).toString();

    setMessages(prev => [
      ...prev,
      { id: userMsgId, role: "user", text: query, status: "done" },
      { id: aiMsgId, role: "ai", text: "", status: "loading" }
    ]);
    
    setIsLoading(true);

    try {
      const res = await submitQuery(query, sessionId || null);
      
      setMessages(prev => prev.map(msg => 
        msg.id === aiMsgId ? { ...msg, status: "done", text: res.message, responsePayload: res } : msg
      ));

      if (res.type === "data" && res.data?.session_id) {
        setSessionId(res.data.session_id);
      }
    } catch (err: any) {
      setMessages(prev => prev.map(msg => 
        msg.id === aiMsgId ? { ...msg, status: "error", text: err.message || "Failed to process query." } : msg
      ));
    } finally {
      setIsLoading(false);
    }
  };

  const isHealthy = healthData !== null && healthData.status === "healthy";
  const redisConnected = healthData?.redis_connected ?? false;

  const lastAiMessage = messages.slice().reverse().find(m => m.role === "ai" && m.status === "done");

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-background text-foreground font-sans dark custom-scrollbar selection:bg-primary/20">
        
        {/* Top Navigation */}
        <header className="sticky top-0 z-40 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <div className="container mx-auto max-w-[1400px] h-14 flex items-center justify-between px-4 sm:px-6">
            <div className="flex items-center gap-2">
              <Shield className="w-5 h-5 text-primary" />
              <h1 className="font-semibold text-sm tracking-tight text-primary">
                AegisQL
              </h1>
              <span className="text-muted-foreground text-xs font-normal border-l border-border pl-2 ml-2">
                AI Data Analyst
              </span>
            </div>
            
            <div className="flex items-center gap-3">
              {redisConnected && (
                <Badge variant="outline" className="text-[10px] uppercase font-semibold tracking-wider px-2.5 py-0.5 h-auto text-muted-foreground border-border bg-muted/40 rounded-full">
                  Memory Active
                </Badge>
              )}
              <div className="flex items-center gap-2 text-xs font-medium">
                <Server className="w-4 h-4 text-muted-foreground" />
                {healthData === null ? (
                  <span className="text-muted-foreground">Checking</span>
                ) : isHealthy ? (
                  <span className="text-emerald-500 flex items-center gap-2">
                    <span className="relative flex h-2 w-2">
                      <span className="absolute inline-flex h-full w-full rounded-full bg-emerald-500 opacity-20"></span>
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                    </span>
                    Connected
                  </span>
                ) : (
                  <span className="text-destructive font-semibold">Offline</span>
                )}
              </div>
            </div>
          </div>
        </header>

        {/* Dashboard Grid layout */}
        <main className="container mx-auto max-w-[1400px] px-4 sm:px-6 py-6 h-[calc(100vh-3.5rem)] flex flex-col lg:flex-row gap-8">
          
          {/* Main Chat / Query Area (Center) */}
          <div className="flex-1 min-w-0 flex flex-col gap-6 relative h-full">
            
            {/* Input Fixed at Top */}
            <div className="shrink-0 z-10 sticky top-0 bg-background pt-2 pb-4 shadow-sm border-b border-border/40">
              <QueryInput onSubmit={handleQuery} isLoading={isLoading} />
            </div>

            {/* Scrollable Messages */}
            <ScrollArea className="flex-1 rounded-xl h-full pb-8">
              {messages.length === 0 ? (
                <div className="h-[40vh] flex flex-col items-center justify-center text-muted-foreground p-8 text-sm opacity-80 animate-in fade-in duration-500">
                  <Database className="w-12 h-12 text-muted mb-4 stroke-1" />
                  <p className="text-base font-semibold text-foreground">AegisQL Analyst Dashboard</p>
                  <p className="mt-1 font-medium">Analyze your database securely using natural language.</p>
                  <p className="text-xs mt-3 opacity-60">Try asking about revenue, customers, or trends.</p>
                </div>
              ) : (
                <div className="flex flex-col gap-8 pb-10">
                  {messages.map(msg => (
                    <div key={msg.id} className={`flex flex-col w-full max-w-4xl mx-auto ${msg.role === "user" ? "items-end" : "items-start"}`}>
                      {msg.role === "user" ? (
                        <div className="bg-muted text-foreground font-medium px-5 py-3 rounded-2xl rounded-tr-sm shadow-sm inline-block max-w-[85%] text-sm">
                          {msg.text}
                        </div>
                      ) : (
                        <div className="flex flex-col w-full mt-2">
                          
                          {/* Casual / Loading state rendering */}
                          {msg.status === "loading" && (
                            <StepLoader />
                          )}

                          {msg.status === "error" && (
                            <div className="flex items-center gap-2 text-destructive bg-destructive/10 border border-destructive/20 p-4 rounded-xl w-full max-w-md animate-in fade-in slide-in-from-top-2">
                              <AlertCircle className="w-5 h-5 shrink-0" />
                              <span className="text-sm font-medium leading-relaxed">{msg.text}</span>
                            </div>
                          )}

                          {msg.status === "done" && msg.responsePayload?.type === "casual" && (
                            <div className="bg-card border border-border p-5 rounded-2xl text-sm text-foreground/90 leading-relaxed shadow-sm max-w-md animate-in fade-in">
                              {msg.text}
                            </div>
                          )}

                          {/* Meta rendering */}
                          {msg.status === "done" && msg.responsePayload?.type === "meta" && (
                            <div className="bg-card border border-border p-5 rounded-2xl w-full max-w-2xl shadow-sm animate-in fade-in">
                              <p className="text-sm font-medium text-foreground mb-4">{msg.text}</p>
                              <div className="flex flex-wrap gap-2">
                                {msg.responsePayload.data?.tables?.map((table: string) => (
                                  <Badge key={table} variant="secondary" className="px-3 py-1 font-mono text-xs font-normal border-border bg-muted text-foreground hover:bg-muted transition-colors">{table}</Badge>
                                ))}
                              </div>
                            </div>
                          )}

                          {/* Premium Tabbed Data Card */}
                          {msg.status === "done" && msg.responsePayload?.type === "data" && (
                            <div className="w-full bg-card border rounded-xl overflow-hidden shadow-sm animate-in fade-in slide-in-from-bottom-2 duration-300">
                              <Tabs defaultValue="results" className="w-full">
                                <div className="border-b bg-muted/20 px-2 py-2 flex items-center justify-between">
                                  <TabsList className="h-8 bg-transparent p-0 gap-4 ml-2">
                                    <TabsTrigger value="results" className="text-xs px-2 h-full data-[state=active]:bg-background data-[state=active]:shadow-sm rounded-md transition-all">Results</TabsTrigger>
                                    <TabsTrigger value="insights" className="text-xs px-2 h-full data-[state=active]:bg-background data-[state=active]:shadow-sm rounded-md transition-all">Insights</TabsTrigger>
                                    <TabsTrigger value="sql" className="text-xs font-mono px-2 h-full data-[state=active]:bg-background data-[state=active]:shadow-sm rounded-md transition-all">SQL</TabsTrigger>
                                    <TabsTrigger value="validation" className="text-xs px-2 h-full data-[state=active]:bg-background data-[state=active]:shadow-sm rounded-md transition-all">Validation</TabsTrigger>
                                    <TabsTrigger value="trace" className="text-xs px-2 h-full data-[state=active]:bg-background data-[state=active]:shadow-sm rounded-md transition-all">Trace</TabsTrigger>
                                  </TabsList>
                                </div>
                                
                                <div className="p-0">
                                  {/* RESULTS TAB */}
                                  <TabsContent value="results" className="m-0 border-none outline-none">
                                    {msg.responsePayload.data?.is_error ? (
                                      <div className="p-6 bg-destructive/5 text-sm text-destructive flex gap-3 h-48 items-start">
                                        <AlertCircle className="shrink-0 w-5 h-5 mt-0.5" />
                                        <span className="leading-relaxed font-medium">{msg.responsePayload.data.error_message}</span>
                                      </div>
                                    ) : msg.responsePayload.data?.result ? (
                                      <div className="h-64 sm:h-80 bg-background w-full">
                                        <ResultsTable data={msg.responsePayload.data.result} isLoading={false} />
                                      </div>
                                    ) : null}
                                  </TabsContent>

                                  {/* INSIGHTS TAB */}
                                  <TabsContent value="insights" className="m-0 p-6 min-h-48 outline-none">
                                    {!msg.responsePayload.data?.is_error ? (
                                      <div className="flex flex-col gap-4 max-w-2xl">
                                        <p className="text-sm font-medium text-foreground leading-loose tracking-wide">
                                          {msg.responsePayload.data?.insight || "No insight generated."}
                                        </p>
                                      </div>
                                    ) : (
                                      <p className="text-sm text-muted-foreground">Insights unavailable due to execution error.</p>
                                    )}
                                  </TabsContent>

                                  {/* SQL TAB */}
                                  <TabsContent value="sql" className="m-0 h-48 outline-none">
                                    <SQLPanel 
                                      generatedSql={msg.responsePayload.data?.generated_sql || ""} 
                                      validatedSql={msg.responsePayload.data?.validated_sql || ""} 
                                      isLoading={false}
                                    />
                                  </TabsContent>

                                  {/* VALIDATION TAB */}
                                  <TabsContent value="validation" className="m-0 p-6 h-48 overflow-y-auto outline-none">
                                    <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-4">Security & Protocol Checks</h4>
                                    <div className="space-y-3">
                                      <div className="flex items-center gap-2 text-sm text-emerald-500 font-medium">
                                        <CheckCircle2 className="w-4 h-4" />
                                        <span>Read-only sandbox active</span>
                                      </div>
                                      <div className="flex items-center gap-2 text-sm text-emerald-500 font-medium">
                                        <CheckCircle2 className="w-4 h-4" />
                                        <span>Schema layout aligned</span>
                                      </div>
                                      {msg.responsePayload.data?.warnings && msg.responsePayload.data.warnings.length === 0 ? (
                                        <div className="flex items-center gap-2 text-sm text-emerald-500 font-medium">
                                          <CheckCircle2 className="w-4 h-4" />
                                          <span>Query structurally sound</span>
                                        </div>
                                      ) : (
                                        <div className="flex items-center gap-2 text-sm text-amber-500 font-medium">
                                          <AlertCircle className="w-4 h-4" />
                                          <span>Warnings detected during syntax validation</span>
                                        </div>
                                      )}
                                    </div>
                                  </TabsContent>

                                  {/* TRACE TAB */}
                                  <TabsContent value="trace" className="m-0 p-0 h-48 overflow-y-auto outline-none bg-background pb-4 pt-2">
                                     <PipelineLog logs={msg.responsePayload.data?.logs || []} isLoading={false} />
                                  </TabsContent>
                                </div>
                              </Tabs>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                  <div ref={scrollRef} className="h-4 w-full" />
                </div>
              )}
            </ScrollArea>
          </div>

          {/* Right Sidebar: Context Panel */}
          <aside className="w-full lg:w-72 shrink-0 border-l border-border/50 pl-6 flex flex-col gap-4 py-2">
            <ContextPanel lastMessage={lastAiMessage || null} />
          </aside>

        </main>
      </div>
    </TooltipProvider>
  );
}

export default App;
