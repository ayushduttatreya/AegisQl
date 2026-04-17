import { useState, useEffect, useCallback } from 'react';
import { Shield, Server } from 'lucide-react';
import { submitQuery, checkHealth } from './api';
import type { HealthResponse } from './types';

import { TooltipProvider } from '@/components/ui/tooltip';
import { QueryInput } from './components/QueryInput';
import { SQLPanel } from './components/SQLPanel';
import { ResultsTable } from './components/ResultsTable';
import { PipelineLog } from './components/PipelineLog';
import { SessionPanel } from './components/SessionPanel';

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { AlertCircle, Terminal, Bot } from 'lucide-react';

import type { ChatMessage } from './types';

const SESSION_KEY = "aegisql_session_id";

function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingText, setLoadingText] = useState("Generating SQL...");
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [sessionId, setSessionId] = useState<string>(() => {
    return localStorage.getItem(SESSION_KEY) || "";
  });

  // Cycle loading text visually because we lack SSE real-time streaming
  useEffect(() => {
    if (!isLoading) return;
    const texts = ["Generating SQL...", "Validating query...", "Executing...", "Analyzing results..."];
    let i = 0;
    const interval = setInterval(() => {
      i = (i + 1) % texts.length;
      setLoadingText(texts[i]);
    }, 1500);
    return () => clearInterval(interval);
  }, [isLoading]);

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
    if (!query.trim()) return;

    const userMsgId = Date.now().toString();
    const aiMsgId = (Date.now() + 1).toString();

    setMessages(prev => [
      ...prev,
      { id: userMsgId, role: "user", text: query, status: "done" },
      { id: aiMsgId, role: "ai", text: "", status: "loading" }
    ]);
    
    setIsLoading(true);
    setLoadingText("Generating SQL...");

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

  const handleNewSession = useCallback(() => {
    setSessionId("");
    setMessages([]);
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
              history={messages.length > 0 && messages[messages.length-1].responsePayload?.type === "data" 
                ? messages[messages.length-1].responsePayload!.data?.session_history || []
                : []}
              onNewSession={handleNewSession}
              redisConnected={redisConnected}
            />
          </aside>

          {/* Main Area */}
          {/* Main Chat Area */}
          <div className="flex-1 min-w-0 flex flex-col gap-4 relative">
            <ScrollArea className="flex-1 p-4 rounded-xl border bg-card/30">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-muted-foreground p-8 text-sm opacity-80">
                  <Bot className="w-12 h-12 text-muted mb-4" />
                  <p className="text-base font-medium text-foreground">AegisQL Chat Assistant</p>
                  <p className="mt-1">I can query your databases, retrieve schema, or help answer questions.</p>
                  <p className="text-xs mt-2 opacity-60">Try: "Top 5 customers" or "What tables exist?"</p>
                </div>
              ) : (
                <div className="flex flex-col gap-6">
                  {messages.map(msg => (
                    <div key={msg.id} className={`flex flex-col max-w-[85%] ${msg.role === "user" ? "self-end items-end" : "self-start items-start"}`}>
                      {msg.role === "user" ? (
                        <div className="bg-primary text-primary-foreground px-4 py-3 rounded-2xl rounded-tr-sm shadow-sm inline-block">
                          {msg.text}
                        </div>
                      ) : (
                        <div className="flex flex-col gap-3 w-full bg-card border px-5 py-4 rounded-2xl rounded-tl-sm shadow-sm relative">
                          <Bot className="absolute -left-3 -top-3 w-6 h-6 p-1 bg-background border rounded-full text-primary" />
                          
                          {/* Casual / Loading state rendering */}
                          {msg.status === "loading" && (
                            <div className="flex items-center gap-3 text-muted-foreground pt-1">
                              <span className="relative flex h-2.5 w-2.5">
                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
                                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-primary"></span>
                              </span>
                              <span className="text-sm font-medium animate-pulse">{loadingText}</span>
                            </div>
                          )}

                          {msg.status === "error" && (
                            <div className="flex items-center gap-2 text-destructive">
                              <AlertCircle className="w-4 h-4" />
                              <span className="text-sm font-medium">{msg.text}</span>
                            </div>
                          )}

                          {msg.status === "done" && msg.responsePayload?.type === "casual" && (
                            <div className="text-sm text-foreground/90 whitespace-pre-wrap leading-relaxed">
                              {msg.text}
                            </div>
                          )}

                          {/* Meta rendering */}
                          {msg.status === "done" && msg.responsePayload?.type === "meta" && (
                            <div className="flex flex-col gap-3 w-full">
                              <p className="text-sm text-muted-foreground">{msg.text}</p>
                              <div className="flex flex-wrap gap-2">
                                {msg.responsePayload.data?.tables?.map((table: string) => (
                                  <Badge key={table} variant="secondary" className="px-3 py-1 font-mono text-xs shadow-sm">{table}</Badge>
                                ))}
                              </div>
                            </div>
                          )}

                          {/* Data query rendering */}
                          {msg.status === "done" && msg.responsePayload?.type === "data" && (
                            <div className="flex flex-col gap-4 w-full [&>*]:max-w-full">
                              
                              {/* Top level insight */}
                              {msg.responsePayload.data?.is_error ? (
                                <div className="p-3 bg-destructive/10 border-destrcutive/20 rounded-lg text-sm text-destructive flex items-center gap-2">
                                  <AlertCircle className="shrink-0 w-4 h-4" />
                                  <span>{msg.responsePayload.data.error_message}</span>
                                </div>
                              ) : (
                                <p className="text-sm text-foreground/90 font-medium leading-relaxed">
                                  {msg.responsePayload.data?.insight || "Query completed."}
                                </p>
                              )}

                              {/* Results Table (embedded inside the message wrapper) */}
                              {!msg.responsePayload.data?.is_error && msg.responsePayload.data?.result && (
                                <div className="border rounded-md overflow-hidden bg-background h-64 shadow-sm">
                                  <ResultsTable data={msg.responsePayload.data.result} isLoading={false} />
                                </div>
                              )}

                              {/* Accordion for Details */}
                              <Accordion type="single" collapsible className="w-full mt-2">
                                <AccordionItem value="details" className="border-none">
                                  <AccordionTrigger className="text-xs hover:no-underline py-2 text-muted-foreground hover:text-foreground">
                                    <span className="flex items-center gap-2">
                                      <Terminal className="w-3.5 h-3.5" />
                                      View Execution Trace & Details
                                    </span>
                                  </AccordionTrigger>
                                  <AccordionContent className="pt-2 pb-0">
                                    <Tabs defaultValue="trace" className="w-full">
                                      <TabsList className="h-7 bg-muted/40 p-0.5 gap-1 mb-2">
                                        <TabsTrigger value="trace" className="text-[10px] px-2.5 h-full data-[state=active]:bg-background shadow-none">Trace</TabsTrigger>
                                        <TabsTrigger value="sql" className="text-[10px] px-2.5 h-full data-[state=active]:bg-background shadow-none">SQL</TabsTrigger>
                                        <TabsTrigger value="logs" className="text-[10px] px-2.5 h-full data-[state=active]:bg-background shadow-none">Raw Logs</TabsTrigger>
                                      </TabsList>
                                      
                                      <div className="bg-background rounded-md border min-h-[120px] max-h-64 overflow-y-auto">
                                        <TabsContent value="trace" className="p-3 mt-0 text-xs font-mono space-y-2">
                                          {msg.responsePayload.trace?.map((t, idx) => (
                                            <div key={idx} className="flex items-start gap-2 border-b border-border/50 pb-2 last:border-0 last:pb-0">
                                              <span className={`px-1.5 py-0.5 rounded-sm text-[9px] uppercase tracking-wider shrink-0 ${
                                                t.status === 'success' ? 'bg-emerald-500/10 text-emerald-500' :
                                                t.status === 'failed' ? 'bg-destructive/10 text-destructive' :
                                                t.status === 'fixed' ? 'bg-amber-500/10 text-amber-500' :
                                                'bg-muted text-muted-foreground'
                                              }`}>{t.status}</span>
                                              <div className="flex flex-col">
                                                <span className="font-semibold">{t.step}</span>
                                                {t.message && <span className="text-muted-foreground opacity-80 mt-0.5">{t.message}</span>}
                                              </div>
                                            </div>
                                          ))}
                                          {(!msg.responsePayload.trace || msg.responsePayload.trace.length === 0) && (
                                            <span className="text-muted-foreground">No execution trace logs found.</span>
                                          )}
                                        </TabsContent>
                                        
                                        <TabsContent value="sql" className="p-0 mt-0 h-full">
                                          <SQLPanel 
                                            generatedSql={msg.responsePayload.data?.generated_sql || ""} 
                                            validatedSql={msg.responsePayload.data?.validated_sql || ""} 
                                            isLoading={false}
                                          />
                                        </TabsContent>

                                        <TabsContent value="logs" className="p-2 mt-0">
                                          <PipelineLog logs={msg.responsePayload.data?.logs || []} isLoading={false} />
                                        </TabsContent>
                                      </div>
                                    </Tabs>
                                  </AccordionContent>
                                </AccordionItem>
                              </Accordion>

                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                  {/* Invisible element to force scroll to bottom */}
                  {isLoading && <div className="h-4" />}
                </div>
              )}
            </ScrollArea>

            {/* Input affixed at the bottom */}
            <div className="shrink-0 mt-2">
              <QueryInput onSubmit={handleQuery} isLoading={isLoading} />
            </div>
          </div>
        </main>
      </div>
    </TooltipProvider>
  );
}

export default App;
