"""Entry 3: draw the knowledge schema (kg/schema.ttl) as one figure."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BOX = {"Customer": (1.3, 3.2, "customer id"), "Order": (5, 3.2, "order id"), "Shipper": (8.7, 3.2, "shipper id"),
       "Document": (5, 5.6, "doc_id"), "Product": (5, 0.6, "product id\nname, alias"), "Category": (8.7, 0.6, "category id"),
       "StockReport": (1.3, 0.6, "doc_id, month")}
LINKS = [("Order", "Customer", "placedBy", (3.15, 3.35)), ("Order", "Shipper", "shippedVia", (6.85, 3.35)),
         ("Order", "Document", "invoicedIn / shippedIn", (6.35, 4.35)), ("Order", "Product", "contains", (5.6, 2.0)),
         ("Product", "Category", "inCategory", (6.85, 0.75)), ("StockReport", "Product", "lists", (3.15, 0.75))]

fig, ax = plt.subplots(figsize=(8.6, 5.2))
for a, b, label, (x, y) in LINKS:
    gap = 30 if BOX[a][0] == BOX[b][0] else 44
    ax.annotate("", BOX[b][:2], BOX[a][:2], arrowprops={"arrowstyle": "-|>", "color": "#526574", "shrinkA": gap, "shrinkB": gap, "lw": 1.5})
    ax.text(x, y, label, ha="center", fontsize=10, color="#176778")
ax.annotate("", (8.7, 0.05), (1.3, 0.05), arrowprops={"arrowstyle": "-|>", "color": "#526574", "lw": 1.5, "connectionstyle": "arc3,rad=0.12"})
ax.text(5, -0.98, "covers", ha="center", fontsize=10, color="#176778")
for name, (x, y, ident) in BOX.items():
    ax.text(x, y, f"{name}\n{ident}", ha="center", va="center", fontsize=10.5, color="#172b3a",
            bbox={"boxstyle": "round,pad=0.45", "fc": "#e7f0f3", "ec": "#176778"})
ax.set_xlim(0, 10)
ax.set_ylim(-1.1, 6.2)
ax.axis("off")
fig.savefig(ROOT / "reports/figures/kg-schema.png", dpi=170, bbox_inches="tight")
