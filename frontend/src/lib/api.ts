export interface RepairTrace {
  stage_name: string;
  error_message: string;
  repair_prompt: string;
  succeeded: boolean;
  attempt_number: number;
}

export interface CompileMetrics {
  execution_times_ms: Record<string, number>;
  total_latency_ms: number;
  repair_attempts: number;
}

export interface CompileResponse {
  success: boolean;
  message: string;
  export_directory: string | null;
  
  ir_ast: any | null;
  architecture_ast: any | null;
  db_ast: any | null;
  api_ast: any | null;
  ui_ast: any | null;
  
  entities_count: number;
  tables_count: number;
  endpoints_count: number;
  components_count: number;
  
  metrics: CompileMetrics;
  repair_history: RepairTrace[];
  validation_errors: any[];
}

export async function compileApp(prompt: string): Promise<CompileResponse> {
  const res = await fetch("http://localhost:8000/api/v1/compile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ 
      prompt, 
      output_dir: "output/generated_app", 
      dry_run: true, 
      force_overwrite: true 
    })
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to compile app");
  }

  return res.json();
}
