"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { compileApp, CompileResponse } from "@/lib/api";
import Editor from "@monaco-editor/react";
import { Loader2, Play, AlertCircle, CheckCircle2, Clock, Activity, FileJson, ShieldCheck, ShieldAlert, Zap, Wrench, ArrowRight } from "lucide-react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export default function Dashboard() {
  const [prompt, setPrompt] = useState("");
  const [activeTab, setActiveTab] = useState<"IR" | "Arch" | "DB" | "API" | "UI" | "Errors" | "Repairs">("IR");
  
  const mutation = useMutation({
    mutationFn: compileApp,
  });

  const res = mutation.data;
  
  const getTabContent = () => {
    if (!res) return "// Awaiting compilation...";
    switch (activeTab) {
      case "IR": return JSON.stringify(res.ir_ast, null, 2);
      case "Arch": return JSON.stringify(res.architecture_ast, null, 2);
      case "DB": return JSON.stringify(res.db_ast, null, 2);
      case "API": return JSON.stringify(res.api_ast, null, 2);
      case "UI": return JSON.stringify(res.ui_ast, null, 2);
      case "Errors": return JSON.stringify(res.validation_errors, null, 2);
      case "Repairs": return JSON.stringify(res.repair_history, null, 2);
      default: return "";
    }
  };

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-100 font-mono flex flex-col">
      {/* Header */}
      <header className="border-b border-neutral-800 bg-neutral-900 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5 text-blue-500" />
          <h1 className="font-bold text-lg tracking-tight">AI App Compiler Dashboard</h1>
        </div>
        <div className="flex items-center gap-4 text-sm text-neutral-400">
          <span className="flex items-center gap-1"><Clock className="w-4 h-4"/> Sync Mode</span>
          <span className="px-2 py-1 bg-neutral-800 rounded text-xs border border-neutral-700">v1.0.0</span>
        </div>
      </header>

      <main className="flex-1 flex overflow-hidden">
        {/* Left Sidebar: Controls & Metrics */}
        <div className="w-1/3 min-w-[400px] border-r border-neutral-800 flex flex-col bg-neutral-900/50 overflow-y-auto">
          <div className="p-6 border-b border-neutral-800">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400 mb-4">Compiler Input</h2>
            <textarea
              className="w-full h-32 bg-neutral-950 border border-neutral-800 rounded-md p-3 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500 resize-none"
              placeholder="Describe the application you want to compile... (e.g. 'Build a CRM with login and a dashboard')"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
            />
            <button
              onClick={() => mutation.mutate(prompt)}
              disabled={mutation.isPending || !prompt.trim()}
              className="mt-4 w-full bg-blue-600 hover:bg-blue-700 disabled:bg-neutral-800 disabled:text-neutral-500 text-white font-semibold py-2 px-4 rounded-md flex items-center justify-center gap-2 transition-colors"
            >
              {mutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {mutation.isPending ? "Compiling AST..." : "Execute Pipeline"}
            </button>
            
            {mutation.isError && (
              <div className="mt-4 p-3 bg-red-900/20 border border-red-900/50 rounded-md flex items-start gap-2 text-red-400 text-sm">
                <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
                <span>{mutation.error.message}</span>
              </div>
            )}
          </div>

          {res && (
            <div className="p-6 flex flex-col gap-6">
              <div>
                <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400 mb-4 flex items-center justify-between">
                  Status
                  {res.success ? (
                    <span className="flex items-center gap-1 text-emerald-400 text-xs bg-emerald-400/10 px-2 py-1 rounded">
                      <CheckCircle2 className="w-3 h-3" /> PASS
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-red-400 text-xs bg-red-400/10 px-2 py-1 rounded">
                      <AlertCircle className="w-3 h-3" /> FAIL
                    </span>
                  )}
                </h2>
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 bg-neutral-950 border border-neutral-800 rounded-md">
                    <div className="text-xs text-neutral-500 mb-1">Total Latency</div>
                    <div className="text-lg">{res.metrics.total_latency_ms}ms</div>
                  </div>
                  <div className="p-3 bg-neutral-950 border border-neutral-800 rounded-md">
                    <div className="text-xs text-neutral-500 mb-1">Repair Attempts</div>
                    <div className="text-lg">{res.metrics.repair_attempts}</div>
                  </div>
                </div>
              </div>

              <div>
                <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400 mb-4">AST Summaries</h2>
                <div className="space-y-2">
                  {[
                    { label: "Entities", count: res.entities_count },
                    { label: "DB Tables", count: res.tables_count },
                    { label: "API Endpoints", count: res.endpoints_count },
                    { label: "UI Components", count: res.components_count },
                  ].map((s) => (
                    <div key={s.label} className="flex items-center justify-between p-2 hover:bg-neutral-800/50 rounded border border-transparent hover:border-neutral-800 transition-colors">
                      <span className="text-sm text-neutral-300">{s.label}</span>
                      <span className="font-mono text-blue-400">{s.count}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-6">
                <div>
                  <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400 mb-4">Pipeline Execution Timeline</h2>
                  <div className="relative border-l border-neutral-700 ml-3 space-y-4 pb-2">
                    {[
                      { id: "IntentExtractionStage", label: "Intent Extraction" },
                      { id: "SystemDesignStage", label: "System Design" },
                      { id: "DBGeneratorStage", label: "DB Generation" },
                      { id: "APIGeneratorStage", label: "API Generation" },
                      { id: "UIGeneratorStage", label: "UI Generation" },
                    ].map((stage, idx) => {
                      const ms = res.metrics?.execution_times_ms?.[stage.id];
                      const isRepaired = res.repair_history?.some(r => r.stage_name === stage.id);
                      const isDone = ms !== undefined;
                      const statusColor = isRepaired ? "bg-yellow-500" : (isDone ? "bg-emerald-500" : "bg-neutral-700");
                      const textColor = isRepaired ? "text-yellow-400" : (isDone ? "text-emerald-400" : "text-neutral-500");

                      return (
                        <div key={stage.id} className="relative pl-6 flex items-center justify-between group">
                          <div className={cn("absolute -left-[5px] w-2.5 h-2.5 rounded-full border border-neutral-900", statusColor)} />
                          <div className="flex items-center gap-2">
                            <span className={cn("text-sm font-medium", textColor)}>{stage.label}</span>
                            {isRepaired && <Wrench className="w-3 h-3 text-yellow-500" title="Repaired via Feedback Loop" />}
                          </div>
                          {isDone && <span className="text-xs text-neutral-500 font-mono">{ms}ms</span>}
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400 mb-4">Validation Integrity</h2>
                  <div className="grid grid-cols-1 gap-2">
                    {[
                      { label: "DB ↔ API Integrity", key: "db_api" },
                      { label: "API ↔ UI Integrity", key: "api_ui" },
                      { label: "Dependency Graph", key: "deps" },
                      { label: "Auth Boundary", key: "auth" },
                    ].map(v => {
                      const pass = res.success || (res.validation_errors?.length === 0);
                      return (
                        <div key={v.key} className="flex items-center justify-between p-2 bg-neutral-950 border border-neutral-800 rounded">
                          <span className="text-xs text-neutral-400">{v.label}</span>
                          {pass ? (
                            <span className="flex items-center gap-1 text-[10px] text-emerald-400 bg-emerald-400/10 px-1.5 py-0.5 rounded font-mono"><ShieldCheck className="w-3 h-3"/> PASS</span>
                          ) : (
                            <span className="flex items-center gap-1 text-[10px] text-red-400 bg-red-400/10 px-1.5 py-0.5 rounded font-mono"><ShieldAlert className="w-3 h-3"/> FAIL</span>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Content: AST Explorer */}
        <div className="flex-1 flex flex-col bg-[#1e1e1e]">
          <div className="flex border-b border-neutral-800 overflow-x-auto">
            {(["IR", "Arch", "DB", "API", "UI", "Repairs", "Errors"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={cn(
                  "px-4 py-3 text-sm border-r border-neutral-800 flex items-center gap-2 hover:bg-neutral-800 transition-colors whitespace-nowrap",
                  activeTab === tab ? "bg-neutral-800 text-blue-400 border-b-2 border-b-blue-500" : "text-neutral-400"
                )}
              >
                <FileJson className="w-4 h-4" />
                {tab === "Arch" ? "Architecture" : tab}
                {tab === "Repairs" && (res?.repair_history?.length ?? 0) > 0 && (
                  <span className="ml-1 bg-yellow-500/20 text-yellow-500 px-1.5 py-0.5 rounded text-[10px]">{res?.repair_history?.length}</span>
                )}
                {tab === "Errors" && (res?.validation_errors?.length ?? 0) > 0 && (
                  <span className="ml-1 bg-red-500/20 text-red-500 px-1.5 py-0.5 rounded text-[10px]">{res?.validation_errors?.length}</span>
                )}
              </button>
            ))}
          </div>
          
          <div className="flex-1 relative overflow-hidden">
            {mutation.isPending && (
              <div className="absolute inset-0 z-20 bg-[#1e1e1e]/80 flex flex-col items-center justify-center gap-4 backdrop-blur-sm">
                <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
                <div className="text-sm text-neutral-400 font-mono">Compiling stages sequentially... this may take 30-60s</div>
              </div>
            )}
            
            {activeTab === "Repairs" && res && res.repair_history?.length > 0 ? (
              <div className="h-full overflow-y-auto p-6 space-y-6 bg-[#1e1e1e]">
                <h2 className="text-lg font-semibold text-neutral-200 mb-4">Repair History & Diffs</h2>
                {res.repair_history.map((repair, i) => (
                  <div key={i} className="bg-neutral-900 border border-neutral-800 rounded-md overflow-hidden">
                    <div className="bg-neutral-800 px-4 py-2 border-b border-neutral-700 flex items-center justify-between">
                      <span className="text-sm font-medium text-yellow-400 flex items-center gap-2"><Wrench className="w-4 h-4" /> {repair.stage_name} (Attempt {repair.attempt_number})</span>
                      <span className={cn("text-xs px-2 py-1 rounded font-semibold tracking-wide", repair.succeeded ? "bg-emerald-500/20 text-emerald-400" : "bg-red-500/20 text-red-400")}>
                        {repair.succeeded ? "RESOLVED" : "FAILED"}
                      </span>
                    </div>
                    <div className="p-4 space-y-4">
                      <div>
                        <div className="text-xs text-neutral-500 uppercase tracking-wider mb-2 font-semibold">Error Encountered</div>
                        <div className="bg-red-950/30 text-red-400 p-3 rounded font-mono text-[11px] leading-relaxed border border-red-900/50 break-words whitespace-pre-wrap">
                          {repair.error_message}
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-neutral-500 uppercase tracking-wider mb-2 font-semibold">Repair Prompt Issued</div>
                        <div className="bg-neutral-950 text-neutral-300 p-3 rounded font-mono text-[11px] leading-relaxed border border-neutral-800 break-words whitespace-pre-wrap">
                          {repair.repair_prompt}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : activeTab === "Repairs" && res && (!res.repair_history || res.repair_history.length === 0) ? (
              <div className="h-full flex flex-col items-center justify-center text-neutral-500 bg-[#1e1e1e]">
                <ShieldCheck className="w-12 h-12 mb-4 text-emerald-500/50" />
                <p>No repairs required. The AST was generated cleanly.</p>
              </div>
            ) : (
              <Editor
                height="100%"
                defaultLanguage="json"
                theme="vs-dark"
                value={getTabContent()}
                options={{
                  readOnly: true,
                  minimap: { enabled: false },
                  fontSize: 13,
                  fontFamily: "var(--font-mono)",
                  padding: { top: 16 },
                  scrollBeyondLastLine: false,
                  wordWrap: "on"
                }}
              />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
