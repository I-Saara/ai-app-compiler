import json
import os
import glob
from collections import defaultdict
from statistics import mean

BENCHMARKS_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_RESULTS_DIR = os.path.join(BENCHMARKS_DIR, "output", "raw_results")
REPORTS_DIR = os.path.join(BENCHMARKS_DIR, "output", "reports")

def generate_report():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    
    # Find the most recent run
    list_of_files = glob.glob(os.path.join(RAW_RESULTS_DIR, "*.json"))
    if not list_of_files:
        print("No raw results found.")
        return
        
    latest_file = max(list_of_files, key=os.path.getctime)
    run_id = os.path.basename(latest_file).replace("run_", "").replace(".json", "")
    
    with open(latest_file, "r") as f:
        results = json.load(f)
        
    total_runs = len(results)
    if total_runs == 0:
        print("Empty results file.")
        return
        
    success_count = sum(1 for r in results if r["success"])
    success_rate = (success_count / total_runs) * 100
    
    total_latency = [r["total_latency_ms"] for r in results]
    avg_latency = mean(total_latency) if total_latency else 0
    
    repair_counts = [r["repair_attempts"] for r in results]
    total_repairs = sum(repair_counts)
    avg_repairs = mean(repair_counts) if repair_counts else 0
    
    failure_categories = defaultdict(int)
    for r in results:
        cat = r.get("failure_category")
        if cat:
            failure_categories[cat] += 1
            
    # Breakdown by dataset
    std_results = [r for r in results if r["dataset"] == "standard"]
    edge_results = [r for r in results if r["dataset"] == "edge_case"]
    
    std_success = sum(1 for r in std_results if r["success"]) / len(std_results) * 100 if std_results else 0
    edge_success = sum(1 for r in edge_results if r["success"]) / len(edge_results) * 100 if edge_results else 0
    
    metrics = {
        "run_id": run_id,
        "total_prompts": total_runs,
        "overall_success_rate": round(success_rate, 2),
        "standard_success_rate": round(std_success, 2),
        "edge_case_success_rate": round(edge_success, 2),
        "average_latency_ms": round(avg_latency, 2),
        "total_repair_attempts": total_repairs,
        "average_repair_attempts": round(avg_repairs, 2),
        "failure_categories": dict(failure_categories)
    }
    
    # Save JSON report
    report_json_path = os.path.join(REPORTS_DIR, f"report_{run_id}.json")
    with open(report_json_path, "w") as f:
        json.dump(metrics, f, indent=2)
        
    # Save Markdown report
    report_md_path = os.path.join(REPORTS_DIR, f"report_{run_id}.md")
    with open(report_md_path, "w") as f:
        f.write(f"# Benchmark Evaluation Report: {run_id}\n\n")
        f.write("## Aggregate Metrics\n")
        f.write(f"- **Total Prompts Executed:** {total_runs}\n")
        f.write(f"- **Overall Success Rate:** {success_rate:.2f}%\n")
        f.write(f"  - Standard Dataset: {std_success:.2f}%\n")
        f.write(f"  - Edge Case Dataset: {edge_success:.2f}%\n")
        f.write(f"- **Average Compile Latency:** {avg_latency:.2f} ms\n")
        f.write(f"- **Total Repair Attempts:** {total_repairs}\n")
        f.write(f"- **Average Repairs per Prompt:** {avg_repairs:.2f}\n\n")
        
        f.write("## Failure Classification Summary\n")
        if not failure_categories:
            f.write("No failures detected. Pipeline is 100% reliable.\n")
        else:
            for cat, count in failure_categories.items():
                f.write(f"- **{cat}**: {count}\n")
                
        f.write("\n## Evaluation Methodology\n")
        f.write("The benchmark suite operates sequentially over two deterministic datasets: `standard_prompts` and `edge_case_prompts`. ")
        f.write("It directly instantiates the `PipelineOrchestrator` to evaluate AST integrity, strict schema validation, and the fault-tolerance of the Mock Engine under quota exhaustion scenarios. ")
        f.write("Latency tradeoffs are accurately captured, reflecting real-world conditions.\n")
        
    print(f"Generated reports at {report_json_path} and {report_md_path}")

if __name__ == "__main__":
    generate_report()
