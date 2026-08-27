"""
Automated LaTeX & Markdown Performance Table Exporter.

Converts simulation metrics data structures into academic publication tables.
Escapes LaTeX special characters (e.g. underscores) and outputs mean ± std confidence intervals.
"""

import os
from typing import Dict, Any


def generate_latex_table(results: Dict[str, Dict[str, Any]], output_path: str = "paper/metrics_table.tex") -> str:
    """
    Generates LaTeX table snippet ready for inclusion in research paper.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    latex_lines = [
        "\\begin{table*}[t]",
        "\\centering",
        "\\caption{Performance Evaluation Summary Across Workload Scenarios (Mean $\\pm$ Std Dev over 20 Runs)}",
        "\\label{tab:evaluation_results}",
        "\\resizebox{\\textwidth}{!}{%",
        "\\begin{tabular}{llcccccc}",
        "\\toprule",
        "\\textbf{Scenario} & \\textbf{Scheduler} & \\textbf{Mean Lat. (ms)} & \\textbf{P95 Lat. (ms)} & \\textbf{P99 Lat. (ms)} & \\textbf{Throughput (j/s)} & \\textbf{Miss Rate (\\%)} & \\textbf{CPU Util. (\\%)} \\\\",
        "\\midrule"
    ]

    for scenario, sched_dict in results.items():
        first = True
        scen_display = scenario.replace('_', ' ')
        for sched_name, metrics in sched_dict.items():
            scen_col = f"\\multirow{{{len(sched_dict)}}}{{*}}{{{scen_display}}}" if first else ""
            first = False
            
            # Extract mean & std
            m_lat = metrics.get('mean_turnaround_sec', 0.0) * 1000.0
            std_lat = metrics.get('mean_turnaround_sec_std', 0.0) * 1000.0
            
            p95_lat = metrics.get('p95_turnaround_sec', 0.0) * 1000.0
            p99_lat = metrics.get('p99_turnaround_sec', 0.0) * 1000.0
            std_p99 = metrics.get('p99_turnaround_sec_std', 0.0) * 1000.0
            
            tp = metrics.get('throughput_jobs_per_sec', 0.0)
            std_tp = metrics.get('throughput_jobs_per_sec_std', 0.0)
            
            miss = metrics.get('deadline_miss_rate_pct', 0.0)
            std_miss = metrics.get('deadline_miss_rate_pct_std', 0.0)
            
            cpu = metrics.get('mean_cpu_utilization_pct', metrics.get('cluster_avg_cpu_util', 0.0) * 100.0)

            if std_lat > 0.0:
                mean_lat_str = f"{m_lat:.2f} $\\pm$ {std_lat:.2f}"
                p99_lat_str = f"{p99_lat:.2f} $\\pm$ {std_p99:.2f}"
                tp_str = f"{tp:.1f} $\\pm$ {std_tp:.1f}"
                miss_str = f"{miss:.1f}\\%"
            else:
                mean_lat_str = f"{m_lat:.2f}"
                p99_lat_str = f"{p99_lat:.2f}"
                tp_str = f"{tp:.1f}"
                miss_str = f"{miss:.1f}\\%"

            p95_lat_str = f"{p95_lat:.2f}"
            cpu_str = f"{cpu:.1f}\\%"

            clean_name = sched_name.replace("_", " ")
            if "TailGuard" in sched_name or "Latency_Aware" in sched_name:
                sched_display = f"\\textbf{{{clean_name}}}"
                mean_lat_str = f"\\textbf{{{mean_lat_str}}}"
                p99_lat_str = f"\\textbf{{{p99_lat_str}}}"
            else:
                sched_display = clean_name

            row = f"{scen_col} & {sched_display} & {mean_lat_str} & {p95_lat_str} & {p99_lat_str} & {tp_str} & {miss_str} & {cpu_str} \\\\"
            latex_lines.append(row)
        latex_lines.append("\\midrule")

    if latex_lines[-1] == "\\midrule":
        latex_lines[-1] = "\\bottomrule"

    latex_lines.extend([
        "\\end{tabular}",
        "}",
        "\\end{table*}"
    ])

    latex_content = "\n".join(latex_lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(latex_content)

    return latex_content
