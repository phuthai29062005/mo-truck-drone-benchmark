"""Slide figures added in the review pass: Route DP moves sketch and normalised convergence.

Run from the repository root:  python3 slides/make_figures3.py
- route_dp_moves.png: labelled sketch of the four Route DP transitions (not a result).
- hv_real_v4.png: HV on two real instances (C101_A, R205_A): median-HV run of PRISM-HGS and of the best
  other algorithm, in the normalised box used by scripts/summarize.py, dominated areas shaded.
- convergence_v4.png: the convergence curves of results/summary_main_lit_ga3.md
  (same computation as scripts/summarize.py), divided by 1.21 so the axis is the
  normalised HV used everywhere else in the deck.
"""
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches
import matplotlib.pyplot as plt

sys.path.insert(0, "scripts")
from summarize import HV_MAX, indicators, load  # noqa: E402
from evaluate import hypervolume_2d  # noqa: E402

NAVY, RED, INK, GREY, ORANGE = "#003366", "#C02034", "#1F2937", "#9AA5B1", "#E08A00"
OUT = "slides/figs"
plt.rcParams["font.family"] = "DejaVu Sans"


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def route_dp_moves():
    """Four panels: route ... v -> j -> k ...; what each transition does with customer j."""
    fig, axes = plt.subplots(1, 4, figsize=(11.0, 3.6))
    heads = [("T", "xe tải\ntới phục vụ j"),
             ("D-C", "drone giao j,\nhạ ở khách\nkế tiếp k"),
             ("D-F", "drone giao j,\nhạ ở điểm\nlinh hoạt f"),
             ("F-jump", "xe tới điểm f\nrồi mới\nphóng drone")]
    v, j, k, f = (0.0, 0.0), (1.6, 1.25), (3.2, 0.0), (2.2, -0.9)
    for ax, (tag, sub) in zip(axes, heads):
        if tag == "T":
            truck = [v, j, k]
            drone = []
            sites = []
        elif tag == "D-C":
            truck = [v, k]
            drone = [v, j, k]
            sites = []
        elif tag == "D-F":
            truck = [v, f, k]
            drone = [v, j, f]
            sites = [f]
        else:
            f2 = (0.9, -0.9)
            truck = [v, f2, k]
            drone = [f2, j, k]
            sites = [f2]
        ax.plot([p[0] for p in truck], [p[1] for p in truck], "-", color=NAVY, lw=3, zorder=2)
        if drone:
            ax.plot([p[0] for p in drone], [p[1] for p in drone], "--", color=RED, lw=2.2, zorder=3)
        ax.scatter([v[0], k[0]], [v[1], k[1]], s=110, color=GREY, zorder=4)
        ax.scatter(*j, s=170, color=ORANGE if tag != "T" else NAVY, zorder=5)
        for s in sites:
            ax.scatter(*s, s=200, marker="^", color=RED, zorder=5)
            ax.annotate("f", s, xytext=(8, -12), textcoords="offset points", fontsize=16, color=RED,
                        fontweight="bold")
        ax.annotate("v", v, xytext=(-16, 6), textcoords="offset points", fontsize=16, color=INK)
        ax.annotate("j", j, xytext=(8, 4), textcoords="offset points", fontsize=17, color=INK,
                    fontweight="bold")
        ax.annotate("k", k, xytext=(6, 6), textcoords="offset points", fontsize=16, color=INK)
        ax.set_title(tag, fontsize=21, color=RED if tag != "T" else NAVY, fontweight="bold", pad=4)
        ax.text(1.6, -1.35, sub, ha="center", va="top", fontsize=15, color=INK)
        ax.set_xlim(-0.5, 3.7)
        ax.set_ylim(-3.1, 1.7)
        ax.axis("off")
    handles = [plt.Line2D([], [], color=NAVY, lw=3, label="xe tải"),
               plt.Line2D([], [], color=RED, lw=2.2, ls="--", label="drone (1 khách / chuyến)"),
               plt.Line2D([], [], marker="^", color=RED, lw=0, ms=10, label="điểm hạ linh hoạt")]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=16, frameon=False,
               bbox_to_anchor=(0.5, -0.12))
    save(fig, "route_dp_moves.png")


def convergence():
    folder = "results/main_lit_cmp_ga3"
    names = ["C101_B", "R101_A", "RC105_B", "C201_A", "C201_B", "R205_A", "R201_B", "RC201_B"]
    runs = load(folder)
    references = indicators(runs)
    fig, ax = plt.subplots(figsize=(6, 4))
    for name in names:
        every = [p for rs in runs[name].values() for r in rs for p in r["front"]]
        lo = [min(p[m] for p in references[name]) for m in range(2)]
        worst = [max(max(p[m] for p in every) - lo[m], 1e-9) for m in range(2)]
        curves = []
        for r in runs[name]["PRISM-HGS"]:
            curves.append([(h["seconds"],
                            hypervolume_2d([[(p[m] - lo[m]) / worst[m] for m in range(2)] for p in h["points"]],
                                           [1.1, 1.1]) / HV_MAX if h["points"] else 0.0)
                           for h in r["history"]])
        grid = [5 * k for k in range(13)]
        mean = []
        for t in grid:
            values = []
            for curve in curves:
                past = [v for s, v in curve if s <= t + 1e-6]
                values.append(past[-1] if past else 0.0)
            mean.append(statistics.mean(values))
        ax.plot(grid, mean, marker=".", label=name)
    ax.set_xlabel("thời gian (s)", fontsize=11)
    ax.set_ylabel("HV chuẩn hoá của archive (trung bình 10 seed)", fontsize=10)
    ax.set_ylim(-0.03, 1.03)
    ax.legend(fontsize=8, loc="lower right")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    save(fig, "convergence_v4.png")


def staircase(points):
    """Outline of the area dominated by points (minimisation) inside the box [.., 1.1]^2."""
    pts = sorted(p for p in points if p[0] < 1.1 and p[1] < 1.1)
    keep = []
    for p in pts:
        if not keep or p[1] < keep[-1][1]:
            keep.append(p)
    xs, ys = [keep[0][0]], [1.1]
    for k, p in enumerate(keep):
        xs += [p[0]]
        ys += [p[1]]
        nxt = keep[k + 1][0] if k + 1 < len(keep) else 1.1
        xs += [nxt]
        ys += [p[1]]
    xs += [1.1]
    ys += [1.1]
    return xs, ys, keep


def hv_real():
    folder = "results/main_lit_cmp_ga3"
    names = ["C101_A", "R205_A"]
    runs = load(folder)
    references = indicators(runs)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.2))
    for ax, name in zip(axes, names):
        by = runs[name]
        every = [p for rs in by.values() for r in rs for p in r["front"]]
        lo = [min(p[m] for p in references[name]) for m in range(2)]
        worst = [max(max(p[m] for p in every) - lo[m], 1e-9) for m in range(2)]

        def norm(points):
            return [((p[0] - lo[0]) / worst[0], (p[1] - lo[1]) / worst[1]) for p in points]

        means = {a: statistics.mean(r["hvn"] for r in rs) for a, rs in by.items()}
        rival = max((a for a in by if a != "PRISM-HGS"), key=lambda a: means[a])
        medians = {}
        for a, rs in by.items():
            ordered = sorted(rs, key=lambda r: r["hv"])
            medians[a] = ordered[len(ordered) // 2]
        ref = norm(references[name])
        ax.step([p[0] for p in sorted(ref)], [p[1] for p in sorted(ref)], where="post", color=GREY, lw=2,
                zorder=2, label="front tham chiếu")
        handles = []
        for a, color in (("PRISM-HGS", RED), (rival, "#5B6573")):
            r = medians[a]
            xs, ys, keep = staircase(norm(r["front"]))
            if a == "PRISM-HGS":
                ax.fill(xs, ys, color=RED, alpha=0.22, lw=0, zorder=1)
                patch = matplotlib.patches.Patch(facecolor=RED, alpha=0.35)
            else:
                ax.fill(xs, ys, facecolor="none", edgecolor="#5B6573", hatch="///", lw=1.2, zorder=2)
                patch = matplotlib.patches.Patch(facecolor="white", edgecolor="#5B6573", hatch="///")
            ax.plot([p[0] for p in keep], [p[1] for p in keep], "o", ms=5, color=color, zorder=4)
            handles.append((patch, "%s (seed %d): HV chuẩn hoá = %.3f" % (a, r["seed"], r["hvn"])))
        handles.append((plt.Line2D([], [], color=GREY, lw=2), "front tham chiếu"))
        ax.plot([1.1], [1.1], "s", color=INK, ms=7, zorder=5)
        ax.annotate("điểm tham chiếu (1.1, 1.1)", (1.1, 1.1), xytext=(-6, 7), textcoords="offset points",
                    ha="right", va="bottom", fontsize=11, color=INK)
        ax.plot([0, 1.1, 1.1], [1.1, 1.1, 0], ":", color=INK, lw=1)
        ax.set_xlim(-0.03, 1.15)
        ax.set_ylim(-0.03, 1.2)
        ax.set_aspect("equal")
        ax.set_title(name, fontsize=15, fontweight="bold", color=NAVY)
        ax.set_xlabel("makespan (đã chuẩn hoá)", fontsize=12)
        ax.set_ylabel("năng lượng (đã chuẩn hoá)", fontsize=12)
        ax.legend([h for h, _ in handles], [t for _, t in handles], fontsize=11, loc="upper center",
                  bbox_to_anchor=(0.5, -0.14), frameon=False)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        print(name, {a: round(medians[a]["hvn"], 3) for a in medians}, "means", {a: round(v, 3) for a, v in means.items()},
              "lo", lo, "worst", worst)
    fig.tight_layout()
    save(fig, "hv_real_v4.png")


if __name__ == "__main__":
    hv_real()
    route_dp_moves()
    convergence()
    print("figures written to", OUT)
