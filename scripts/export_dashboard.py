"""Export dashboard measurements as a report panel, not a browser screenshot."""
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ari3217-matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
stats = json.loads((ROOT / "reports/dashboard-stats.json").read_text())
load = json.loads((ROOT / "reports/load-results.json").read_text())
fig = plt.figure(figsize=(11, 6), facecolor="#f4f6f8")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_axis_off()
ax.text(.055, .91, "Task 04 | Monitoring dashboard", fontsize=22, weight="bold", color="#172b3a")
ax.text(.055, .855, "Export of recorded dashboard values after the controlled load test", fontsize=11, color="#526574")
cards = [
    ("Predictions saved", str(stats["stored_predictions"]), "Persistent database, including refusals"),
    ("p95 handler time", f"{stats['handler_p95_ms']:.1f} ms", "240 samples since restart; includes logging"),
    ("Mean question length", f"{stats['mean_question_chars']:.1f}", "Input feature: characters per stored question"),
    ("Refusals saved", str(stats["stored_refusals"]), "Unsupported or unavailable answers"),
]
for (title, value, note), (x, y) in zip(cards, [(.055,.53),(.525,.53),(.055,.23),(.525,.23)]):
    ax.add_patch(FancyBboxPatch((x,y),.42,.24,boxstyle="round,pad=0.012",facecolor="white",edgecolor="#dbe3e9"))
    ax.text(x+.02,y+.185,title,fontsize=12,color="#526574")
    ax.text(x+.02,y+.09,value,fontsize=30,weight="bold",color="#172b3a")
    ax.text(x+.02,y+.025,note,fontsize=9,color="#526574")
ax.text(.055,.145,f"Load test: {load['requests']} requests | {load['errors']} HTTP errors | end-to-end p95 {load['p95_end_to_end_ms']:.1f} ms",fontsize=12,weight="bold",color="#172b3a")
ax.text(.055,.09,"Healthy service metrics do not establish answer or citation accuracy.",fontsize=11,color="#526574")
ax.text(.055,.045,"Sources: dashboard-stats.json and load-results.json | Model "+stats['model_version'][:16]+"...",fontsize=9,color="#526574")
for extension in ["png","svg"]:
    fig.savefig(ROOT / f"reports/dashboard-panel.{extension}",dpi=180,facecolor=fig.get_facecolor())
plt.close(fig)
print("Saved measured dashboard panel as PNG and SVG.")
