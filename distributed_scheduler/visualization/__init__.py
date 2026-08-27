"""
Visualization Package Initialization.
"""

from distributed_scheduler.visualization.plots import generate_all_plots
from distributed_scheduler.visualization.report_gen import generate_latex_table
from distributed_scheduler.visualization.html_report import generate_html_report

__all__ = [
    "generate_all_plots",
    "generate_latex_table",
    "generate_html_report"
]
