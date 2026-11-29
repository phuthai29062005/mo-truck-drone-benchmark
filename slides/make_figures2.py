"""More slide figures: concept sketch, variants A/B, Outer Split, Gap/Spread, HV, formulas.

Run from the repository root:  python3 slides/make_figures2.py
The A/B map uses the real instance files. The Outer Split, Gap/Spread and HV
pictures are labelled sketches with made-up numbers (they explain the method,
they are not results).
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

NAVY, RED, INK, GREY, ORANGE = "#003366", "#C02034", "#1F2937", "#9AA5B1", "#E08A00"
OUT = "slides/figs"
os.makedirs(OUT, exist_ok=True)
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["mathtext.fontset"] = "cm"


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


# ---------------------------------------------------------------- variants A and B (real data)
def variants():
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 5.0))
    for ax, suffix, head in zip(axes, "AB", ["Solomon nguyên vẹn",
                                             "15 khách bị cắt đường bộ"]):
        inst = json.load(open(f"instances/R201_{suffix}.json"))
        cs = inst["customers"]
        # The model only uses the forced flags in variant B (truck_drone/model.py).
        is_b = inst["variant"].startswith("B")
        forced = [c for c in cs if c["forced_drone"]] if is_b else []
        normal = [c for c in cs if not c["truck_only"] and c not in forced]
        truck = [c for c in cs if c["truck_only"]]
        ax.scatter([c["x"] for c in normal], [c["y"] for c in normal], s=22, color=GREY, zorder=2,
                   label="khách: xe tải hoặc drone")
        ax.scatter([c["x"] for c in truck], [c["y"] for c in truck], s=46, marker="s", facecolor="white",
                   edgecolor=INK, lw=1.4, zorder=3, label="khách > 30 kg: chỉ xe tải")
        if forced:
            ax.scatter([c["x"] for c in forced], [c["y"] for c in forced], s=110, marker="X", color=ORANGE,
                       edgecolor="white", lw=0.6, zorder=4, label="khách bị cắt đường bộ: chỉ drone")
        fs = inst["flexible_sites"]
        ax.scatter([f["x"] for f in fs], [f["y"] for f in fs], s=120, marker="^", color=RED, zorder=5,
                   label="điểm hạ linh hoạt F1–F10")
        for f in fs:
            ax.annotate(f["id"], (f["x"], f["y"]), xytext=(5, 5), textcoords="offset points",
                        fontsize=12, color=RED, fontweight="bold")
        d = inst["depot"]
        ax.scatter([d["x"]], [d["y"]], s=170, marker="s", color=NAVY, zorder=6, label="depot")
        ax.set_title(f"Biến thể {suffix} (R201_{suffix})\n{head}", fontsize=17, color=NAVY, fontweight="bold")
        ax.set_aspect("equal")
        ax.set_xlim(-2, 90)
        ax.set_ylim(-2, 82)
        ax.set_xticks([0, 40, 80])
        ax.set_yticks([0, 40, 80])
        ax.tick_params(labelsize=12, colors="#5B6573")
        for s in ax.spines.values():
            s.set_color("#CCCCCC")
    h, lab = axes[1].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, fontsize=14, frameon=False, bbox_to_anchor=(0.5, -0.13))
    fig.text(0.5, -0.17, "1 đơn vị = 0.5 km (vùng 50 × 50 km)", ha="center", fontsize=12, color="#5B6573")
    save(fig, "variants_R201.png")


# ---------------------------------------------------------------- concept sketch
def concept():
    """Three numbered steps: launch from a truck stop, fly over the cut road, land at a flexible site."""
    fig, ax = plt.subplots(figsize=(6.2, 5.3))
    ax.add_patch(Rectangle((6.3, 0.6), 5.5, 4.5, color="#FBEAEC", zorder=0))
    ax.text(9.05, 4.75, "vùng bị cô lập", ha="center", fontsize=13, color=RED, fontweight="bold")
    depot, c1, launch, site, c2 = (0.6, 2.8), (2.0, 4.3), (4.6, 4.3), (4.8, 1.2), (2.1, 1.1)
    iso = (7.9, 2.8)
    road_start = (4.7, 2.8)
    # the only road into the isolated area, cut at its edge
    ax.plot([road_start[0], iso[0]], [road_start[1], iso[1]], color="#B8C0CA", lw=7, solid_capstyle="butt", zorder=1)
    for dx in (-1, 1):
        ax.plot([6.3 - 0.28, 6.3 + 0.28], [2.8 - 0.3 * dx, 2.8 + 0.3 * dx], "-", color=RED, lw=4.5, zorder=3)
    # truck route with direction arrows
    route = [depot, c1, launch, site, c2, depot]
    ax.plot([p[0] for p in route], [p[1] for p in route], "-", color=NAVY, lw=3, zorder=2)
    for p, q in zip(route, route[1:]):
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        ax.annotate("", xy=(m[0] + (q[0] - p[0]) * 0.06, m[1] + (q[1] - p[1]) * 0.06), xytext=m,
                    arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=0, mutation_scale=18), zorder=2)
    # drone sortie
    for p, q in [(launch, iso), (iso, site)]:
        ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.4, ls="--",
                                                        mutation_scale=16, shrinkA=8, shrinkB=11), zorder=3)
    ax.scatter(*depot, s=260, marker="s", color=NAVY, zorder=5)
    ax.scatter([c1[0], c2[0], launch[0]], [c1[1], c2[1], launch[1]], s=110, color=GREY, zorder=5)
    ax.scatter(*site, s=280, marker="^", color=RED, zorder=5)
    ax.scatter(*iso, s=280, marker="X", color=ORANGE, edgecolor="white", zorder=5)
    ax.text(depot[0], depot[1] - 0.5, "depot", ha="center", fontsize=12, color=NAVY)
    ax.text(3.3, 4.45, "xe tải", ha="center", va="bottom", fontsize=12, color=NAVY, fontweight="bold")
    ax.text(iso[0] + 0.35, iso[1], "khách chỉ\ndrone tới được", ha="left", va="center", fontsize=11.5,
            color=ORANGE, fontweight="bold")

    def badge(x, y, n):
        ax.scatter(x, y, s=430, color=RED, zorder=6)
        ax.text(x, y, n, ha="center", va="center", fontsize=12, color="white", fontweight="bold", zorder=7)

    badge(launch[0], launch[1] + 0.6, "1")
    badge(iso[0], iso[1] + 0.65, "2")
    badge(site[0] + 0.6, site[1] - 0.4, "3")
    steps = ["Xe tải dừng ở một điểm, phóng drone",
             "Drone bay qua chỗ đường bộ bị cắt (dấu X đỏ), giao hàng",
             "Drone hạ ở điểm hạ linh hoạt (tam giác); xe tải tới đón và sạc pin"]
    for k, line in enumerate(steps):
        y = 0.05 - k * 0.55
        badge(0.45, y, str(k + 1))
        ax.text(0.9, y, line, ha="left", va="center", fontsize=12, color=INK)
    ax.set_xlim(0, 11.9)
    ax.set_ylim(-1.35, 5.15)
    ax.axis("off")
    save(fig, "concept.png")


# ---------------------------------------------------------------- Outer Split sketch
def outer_split():
    r1 = [(300, 20), (340, 15), (400, 12)]
    r2 = [(280, 25), (350, 18)]
    combos = [(max(a[0], b[0]), a[1] + b[1]) for a in r1 for b in r2]
    front = [p for p in combos if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in combos)]
    dom = [p for p in combos if p not in front]
    fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.4))
    for ax, pts, head, col in [(axes[0], r1, "Front của route 1 (Route DP)", NAVY),
                               (axes[1], r2, "Front của route 2 (Route DP)", NAVY)]:
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=col, ms=9, lw=1.5)
        for p in pts:
            ax.annotate(f"({p[0]}, {p[1]})", p, xytext=(6, 6), textcoords="offset points", fontsize=11)
        ax.set_title(head, fontsize=13, color=NAVY, fontweight="bold")
    ax = axes[2]
    ax.scatter([p[0] for p in dom], [p[1] for p in dom], marker="x", s=70, color=GREY, label="bị trội → bỏ")
    front.sort()
    ax.plot([p[0] for p in front], [p[1] for p in front], "o-", color=RED, ms=9, lw=1.8, label="front của lời giải")
    for p in front:
        ax.annotate(f"({p[0]}, {p[1]})", p, xytext=(6, 6), textcoords="offset points", fontsize=11, color=RED)
    ax.set_title("Ghép: (max T, tổng E)", fontsize=13, color=RED, fontweight="bold")
    ax.legend(fontsize=10, frameon=False, loc="lower left")
    for ax in axes:
        ax.set_xlabel("makespan T (phút)", fontsize=11)
        if ax is axes[0]:
            ax.set_ylabel("năng lượng E", fontsize=11)
        ax.tick_params(labelsize=10)
        ax.margins(0.25)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.tight_layout(w_pad=6)
    for left, right, sym in [(axes[0], axes[1], "⊕"), (axes[1], axes[2], "=")]:
        x = (left.get_position().x1 + right.get_position().x0) / 2 - 0.004
        fig.text(x, 0.55, sym, fontsize=30, color=RED, ha="center", va="center")
    save(fig, "outer_split.png")


# ---------------------------------------------------------------- Gap and Spread sketch
def gap_spread():
    pts = [(760, 132), (770, 118), (780, 112), (830, 101), (840, 99)]
    fig, ax = plt.subplots(figsize=(6.0, 4.4))
    ax.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=NAVY, ms=9, lw=1.6, zorder=3,
            label="archive (front hiện có)")
    a, b = pts[2], pts[3]
    ax.add_patch(Rectangle((a[0], b[1]), b[0] - a[0], a[1] - b[1], color="#FBEAEC", zorder=1))
    ax.text((a[0] + b[0]) / 2, b[1] - 2.0, "khe lớn nhất (ΔT × ΔE)", ha="center", va="top",
            fontsize=12, color=RED)
    for p in (a, b):
        ax.scatter(*p, s=200, facecolor="none", edgecolor=RED, lw=2, zorder=4)
    ax.annotate("Gap: phá – sửa\ntừ 2 đầu mút", b, xytext=(-40, 40), textcoords="offset points", fontsize=12,
                color=RED, fontweight="bold")
    m = pts[0]
    ax.annotate("", xy=(742, 136), xytext=(m[0] - 1, m[1] + 0.5),
                arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2.5, mutation_scale=20))
    ax.scatter(*m, s=200, facecolor="none", edgecolor=ORANGE, lw=2, zorder=4)
    ax.text(727, 128, "Spread: từ\nlời giải\nmakespan\nnhỏ nhất,\nđẩy sang trái", fontsize=12, color=ORANGE,
            fontweight="bold", va="top")
    ax.set_xlabel("makespan (phút)", fontsize=12)
    ax.set_ylabel("năng lượng (số pin)", fontsize=12)
    ax.set_xlim(725, 855)
    ax.set_ylim(94, 142)
    ax.tick_params(labelsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("Minh hoạ (số giả định)", fontsize=11, color="#5B6573")
    save(fig, "gap_spread.png")


# ---------------------------------------------------------------- HV sketch
def hv():
    good = [(0.0, 0.95), (0.12, 0.55), (0.3, 0.3), (0.55, 0.12), (0.85, 0.02)]
    weak = [(0.25, 0.9), (0.6, 0.6)]
    ref = (1.1, 1.1)
    fig, ax = plt.subplots(figsize=(6.2, 5.2))

    def stairs(front, color, alpha, label):
        front = sorted(front)
        xs, ys = [], []
        for k, (x, y) in enumerate(front):
            nxt = front[k + 1][0] if k + 1 < len(front) else ref[0]
            ax.add_patch(Rectangle((x, y), nxt - x, ref[1] - y, color=color, alpha=alpha, lw=0, zorder=1))
        ax.scatter([p[0] for p in front], [p[1] for p in front], s=70, color=color, zorder=4, label=label)

    stairs(good, RED, 0.22, "front A: HV lớn")
    stairs(weak, "#5B6573", 0.35, "front B: HV nhỏ")
    ax.scatter(*ref, marker="*", s=320, color=NAVY, zorder=5)
    ax.annotate("điểm tham chiếu (1.1, 1.1)", ref, xytext=(-175, 10), textcoords="offset points",
                fontsize=12, color=NAVY)
    ax.plot([0, 1, 1, 0, 0], [0, 0, 1, 1, 0], ":", color="#5B6573", lw=1)
    ax.text(0.02, -0.08, "min trên front tham chiếu = 0", fontsize=10, color="#5B6573")
    ax.text(0.62, 1.02, "max = 1", fontsize=10, color="#5B6573")
    ax.set_xlabel("makespan (chuẩn hoá)", fontsize=12)
    ax.set_ylabel("năng lượng (chuẩn hoá)", fontsize=12)
    ax.set_xlim(-0.05, 1.2)
    ax.set_ylim(-0.12, 1.2)
    ax.legend(fontsize=11, frameon=False, loc="lower left", bbox_to_anchor=(0.02, 0.1))
    ax.tick_params(labelsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("Minh hoạ: HV = diện tích bị front trội, tới điểm tham chiếu", fontsize=12, color=INK)
    save(fig, "hv.png")


# ---------------------------------------------------------------- formulas
EQ = {
    "eq_f1": r"$\min\ f_1 = T_{\max} = \max_{k \in K}\ A_{k,H_k}$",
    "eq_f2": r"$\min\ f_2 = \sum_{k,h} E^{T}_{k,h} + \frac{1}{\eta_c} \sum_{k,h} u_{k,h}\, E^{D}_{k,h}$",
    "eq_ed": r"$E^{D}_{ijg} = (P_0 + \alpha\, d_j)\,\tau^{D}_{ij} + P_0\,\tau^{D}_{jg} + P_{hover}\, H^{D}$",
    "eq_sync": r"$A_{k,h+1} = D_{k,h} + \max(\Delta^{T}, \Delta^{D}) + r$",
    "eq_wait": r"$H^{D} = \max(0, \Delta^{T} - \Delta^{D}), \quad W^{T} = \max(0, \Delta^{D} - \Delta^{T})$",
    "eq_bat": r"$E^{D}_{k,h} + B_{\min} \ \leq\ B_{k,h} + q_{k,h} \ \leq\ B_{\max}$",
    "eq_chg": r"$q_{k,h} \leq \eta_c\, \rho\, \left(c_{k,h} + (1 - u_{k,h})\, \tau^{T}_{k,h}\right)$",
    "eq_tw": r"$\sum_{i \in C} w_i \max(0,\ S_i - l_i) \ \leq\ \varepsilon_L$",
    "eq_sp": r"$\min \sum_{r \in \Omega} E_r x_r \quad \mathrm{s.t.} \quad \sum_{r \ni i} x_r = 1\ \ \forall i \in C, "
             r"\quad \sum_{r} x_r \leq M, \quad \sum_{r} L_r x_r \leq \varepsilon_L, \quad x_r \in \{0,1\},"
             r"\ \ x_r = 0\ \mathrm{if}\ T_r > \tau$",
}


def formulas(size=24):
    for name, tex in EQ.items():
        fig = plt.figure(figsize=(0.1, 0.1))
        fig.text(0, 0, tex, fontsize=size, color=INK)
        fig.savefig(os.path.join(OUT, name + ".png"), dpi=300, transparent=True, bbox_inches="tight",
                    pad_inches=0.02)
        plt.close(fig)
    fig = plt.figure(figsize=(0.1, 0.1))
    fig.text(0, 0, EQ["eq_sp"], fontsize=20, color="white")
    fig.savefig(os.path.join(OUT, "eq_sp_white.png"), dpi=300, transparent=True, bbox_inches="tight",
                pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    variants()
    concept()
    outer_split()
    gap_spread()
    hv()
    formulas()
    print("figures written to", OUT)
