"""Figures for the slide deck (route map of a real PRISM-HGS v4 solution)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAVY, RED = "#003366", "#C02034"
COLORS = ["#003366", "#C02034", "#2E8B57", "#E08A00", "#6A3D9A", "#1F78B4"]

inst = json.load(open("instances/R201_A.json"))
xy = {0: (inst["depot"]["x"], inst["depot"]["y"])}
for c in inst["customers"]:
    xy[c["id"]] = (c["x"], c["y"])
for f in inst["flexible_sites"]:
    xy[f["id"]] = (f["x"], f["y"])

run = json.load(open("results/v4/PRISM-HGS/R201_A_s1.json"))
sol = min(run["pareto_front"], key=lambda p: p["makespan"])

fig, ax = plt.subplots(figsize=(6.6, 6.0), dpi=200)
ax.scatter([xy[c["id"]][0] for c in inst["customers"]], [xy[c["id"]][1] for c in inst["customers"]],
           s=10, color="#9AA5B1", zorder=2, label="khách hàng")
for k, route in enumerate(sol["routes"]):
    col = COLORS[k % len(COLORS)]
    nodes = route["truck_route"]
    ax.plot([xy[n][0] for n in nodes], [xy[n][1] for n in nodes], "-", color=col, lw=1.4, zorder=3)
    for s in route["segments"]:
        if s["type"] == "drone":
            a, j, b = xy[s["from"]], xy[s["drone_customer"]], xy[s["to"]]
            ax.plot([a[0], j[0], b[0]], [a[1], j[1], b[1]], "--", color=col, lw=0.9, alpha=0.9, zorder=3)
            ax.scatter([j[0]], [j[1]], s=14, marker="o", facecolor="white", edgecolor=col, lw=1, zorder=4)
fx = [xy[f["id"]] for f in inst["flexible_sites"]]
ax.scatter([p[0] for p in fx], [p[1] for p in fx], s=46, marker="^", color=RED, zorder=5, label="điểm hạ linh hoạt")
ax.scatter([xy[0][0]], [xy[0][1]], s=90, marker="s", color=NAVY, zorder=6, label="depot")
ax.plot([], [], "-", color="black", lw=1.4, label="xe tải")
ax.plot([], [], "--", color="black", lw=0.9, label="drone (1 khách/chuyến)")
ax.set_title(f"R201_A — lời giải PRISM-HGS: {len(sol['routes'])} xe, {sol['n_drone_sorties']} chuyến drone\n"
             f"makespan {sol['makespan']:.0f} phút, năng lượng {sol['energy']:.1f} pin ({sol['energy']*3.9688:.0f} kWh)",
             fontsize=12)
ax.set_aspect("equal")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_color("#CCCCCC")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, fontsize=10, frameon=False)
fig.tight_layout()
fig.savefig("slides/figs/route_R201_A.png", bbox_inches="tight", pad_inches=0.03)
print(sol["makespan"], sol["energy"], len(sol["routes"]), sol["n_drone_sorties"])
