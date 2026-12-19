#!/usr/bin/env python3
"""Summarise a results folder into tables, statistics and Pareto plots.

  python scripts/summarize.py results/v1 --out results/summary.md --figures results/figures

Per instance, the reference front is the non-dominated union of every run of
every algorithm in the folder. HV (docs/evaluation.md): objectives are scaled
from the reference front's ideal point (0) to the worst value found by any run
of any algorithm (1), and the reference point is (1.1, 1.1). IGD+ and epsilon:
objectives are scaled by the reference front's ideal and nadir (by the range
of all points if the front is a single point in some objective). A run without a feasible solution has HV 0
and IGD+ / epsilon = inf. Pairwise tests: two-sided Wilcoxon rank-sum
(Mann-Whitney U, exact for small samples), alpha = 0.05, on HV.
"""

import argparse
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import epsilon_indicator, filter_nondominated, hypervolume_2d, igd_plus  # noqa: E402

PROPOSED = "PRISM-HGS"
ORDER = ["PRISM-HGS", "NSGA-II", "NSGA-III", "MOEA/D", "NSALNS", "NSGA-II+", "NSGA-III+", "MOEA/D+", "NSALNS+"]
ALPHA = 0.05
HV_MAX = 1.1 * 1.1        # reference point (1.1, 1.1) on objectives scaled to [0, 1]


def load(folder):
    runs = defaultdict(lambda: defaultdict(list))     # instance -> algorithm -> [run]
    for path in sorted(Path(folder).glob("*/*.json")):
        with open(path) as f:
            data = json.load(f)
        front = [(p["makespan"], p["energy"]) for p in data["pareto_front"]]
        runs[data["instance"]][data["algorithm"]].append(dict(
            seed=data["seed"], front=front, runtime=data.get("runtime_seconds", math.nan),
            history=data.get("history", []),
            evaluations=data.get("n_evaluations", 0),
            over_horizon=sum(p["makespan"] > HORIZON.get(data["instance"], math.inf) for p in data["pareto_front"])))
    return runs


HORIZON = {}


def indicators(runs):
    """Add hv, igd, eps to every run; return the reference front per instance."""
    references = {}
    for name, by_algorithm in runs.items():
        every = [p for rs in by_algorithm.values() for r in rs for p in r["front"]]
        if not every:
            references[name] = []
            for rs in by_algorithm.values():
                for r in rs:
                    r.update(hv=0.0, igd=math.inf, eps=math.inf)
            continue
        reference = sorted(set(map(tuple, filter_nondominated([list(p) for p in every]))))
        references[name] = reference
        lo = [min(p[m] for p in reference) for m in range(2)]
        span = []
        for m in range(2):
            s = max(p[m] for p in reference) - lo[m]
            if s < 1e-9:
                s = max(p[m] for p in every) - lo[m]
            span.append(max(s, 1e-9))

        def norm(points):
            return [[(p[m] - lo[m]) / span[m] for m in range(2)] for p in points]

        # HV box: ideal of the reference front to the worst value found by any run.
        worst = [max(max(p[m] for p in every) - lo[m], 1e-9) for m in range(2)]

        def norm_hv(points):
            return [[(p[m] - lo[m]) / worst[m] for m in range(2)] for p in points]

        ref_n = norm(reference)
        for rs in by_algorithm.values():
            for r in rs:
                if r["front"]:
                    f = norm(r["front"])
                    r.update(hv=hypervolume_2d(norm_hv(r["front"]), [1.1, 1.1]), igd=igd_plus(f, ref_n),
                             eps=epsilon_indicator(f, ref_n))
                else:
                    r.update(hv=0.0, igd=math.inf, eps=math.inf)
                r["hvn"] = r["hv"] / HV_MAX      # normalised HV in [0, 1]
    return references


def ranksum(a, b):
    from scipy.stats import mannwhitneyu
    if len(a) < 2 or len(b) < 2 or (len(set(a)) == 1 and set(a) == set(b)):
        return 1.0
    return mannwhitneyu(a, b, alternative="two-sided").pvalue


def fmt(values, digits=3):
    finite = [v for v in values if math.isfinite(v)]
    if not finite:
        return "–"
    if len(finite) == 1:
        return f"{finite[0]:.{digits}f}"
    return f"{statistics.mean(finite):.{digits}f} ± {statistics.stdev(finite):.{digits}f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--figures", type=Path)
    parser.add_argument("--plot", nargs="*", default=[], help="Instances to plot")
    parser.add_argument("--title", default="Kết quả so sánh")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    for path in (root / "instances").glob("*.json"):
        with open(path) as f:
            HORIZON[path.stem] = json.load(f).get("horizon", math.inf)

    runs = load(args.folder)
    references = indicators(runs)
    algorithms = [a for a in ORDER if any(a in v for v in runs.values())]
    names = sorted(runs, key=lambda n: (n.split("_")[0].rstrip("0123456789"), n))
    lines = [f"# {args.title}", "", f"Thư mục kết quả: `{args.folder}`. Sinh bởi `scripts/summarize.py`.", ""]
    seeds = sorted({r["seed"] for v in runs.values() for rs in v.values() for r in rs})
    lines += [f"- Instance: {len(names)}; seed: {', '.join(map(str, seeds))}; thuật toán: {', '.join(algorithms)}.",
              "- Front tham chiếu của mỗi instance = các điểm không bị trội trong hợp mọi lần chạy của mọi thuật toán. HV: mỗi mục tiêu co về [0, 1] từ điểm lý tưởng của front tham chiếu tới giá trị tệ nhất mọi lần chạy tìm thấy, điểm tham chiếu (1.1, 1.1) (`docs/evaluation.md`). Cao hơn là tốt hơn, tối đa 1.21.",
              "- HV chuẩn hoá = HV / 1.21, nằm trong [0, 1] (1 = front chứa điểm lý tưởng). Chỉ đổi thang đo: thứ hạng và kiểm định Wilcoxon giữ nguyên.",
              "- IGD+ và ε (cộng) so với front tham chiếu, mục tiêu co theo khoảng [lý tưởng, nadir] của front tham chiếu. Thấp hơn là tốt hơn. Trung bình chỉ trên các lần chạy có lời giải khả thi.",
              "- Ký hiệu cạnh baseline: `+` PRISM-HGS tốt hơn có ý nghĩa (Wilcoxon rank-sum hai phía, α = 0.05, theo HV), `−` kém hơn có ý nghĩa, `≈` không khác biệt có ý nghĩa.",
              ""]

    # ---- per-instance HV table ----
    lines += ["## HV theo instance (trung bình ± độ lệch chuẩn; (k/n) = số lần chạy có lời giải khả thi)", ""]
    lines.append("| Instance | " + " | ".join(algorithms) + " |")
    lines.append("|---" * (len(algorithms) + 1) + "|")
    wins = defaultdict(lambda: [0, 0, 0])
    for name in names:
        cells = []
        means = {a: statistics.mean([r["hv"] for r in runs[name][a]]) if runs[name].get(a) else -1 for a in algorithms}
        best = max(means.values())
        for a in algorithms:
            rs = runs[name].get(a, [])
            if not rs:
                cells.append("–")
                continue
            hv = [r["hv"] for r in rs]
            text = f"{fmt(hv)} ({sum(1 for r in rs if r['front'])}/{len(rs)})"
            if means[a] == best:
                text = f"**{text}**"
            if a != PROPOSED and runs[name].get(PROPOSED):
                mine = [r["hv"] for r in runs[name][PROPOSED]]
                p = ranksum(mine, hv)
                if p < ALPHA and statistics.mean(mine) > statistics.mean(hv):
                    mark = "+"
                    wins[a][0] += 1
                elif p < ALPHA:
                    mark = "−"
                    wins[a][2] += 1
                else:
                    mark = "≈"
                    wins[a][1] += 1
                text += f" {mark}"
            cells.append(text)
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines.append("")

    lines += ["## HV chuẩn hoá theo instance (HV / 1.21, trong [0, 1]; trung bình ± độ lệch chuẩn)", ""]
    lines.append("| Instance | " + " | ".join(algorithms) + " |")
    lines.append("|---" * (len(algorithms) + 1) + "|")
    for name in names:
        means = {a: statistics.mean([r["hvn"] for r in runs[name][a]]) if runs[name].get(a) else -1 for a in algorithms}
        best = max(means.values())
        cells = []
        for a in algorithms:
            rs = runs[name].get(a, [])
            if not rs:
                cells.append("–")
                continue
            text = fmt([r["hvn"] for r in rs])
            cells.append(f"**{text}**" if means[a] == best else text)
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    cells = []
    for a in algorithms:
        values = [r["hvn"] for n in names for r in runs[n].get(a, [])]
        cells.append(f"{statistics.mean(values):.3f}" if values else "–")
    lines.append("| Trung bình | " + " | ".join(cells) + " |")
    lines.append("")

    if PROPOSED in algorithms:
        lines += ["## Thắng / hòa / thua của PRISM-HGS (Wilcoxon rank-sum trên HV, α = 0.05)", "",
                  "| So với | Thắng | Hòa | Thua |", "|---|---|---|---|"]
        for a in algorithms:
            if a != PROPOSED:
                w, t, l = wins[a]
                lines.append(f"| {a} | {w} | {t} | {l} |")
        lines.append("")

    # ---- averages by family/variant and overall ----
    def group_key(name):
        base, variant = name.split("_")
        fam = base.rstrip("0123456789")
        fam += base[len(fam)]          # C1, C2, R1, R2, RC1, RC2
        return f"{fam}_{variant}"

    groups = defaultdict(list)
    for name in names:
        groups[group_key(name)].append(name)
    lines += ["## Trung bình theo họ và biến thể", "",
              "| Nhóm | Chỉ số | " + " | ".join(algorithms) + " |", "|---" * (len(algorithms) + 2) + "|"]

    def collect(group_names, a, key):
        return [r[key] for n in group_names for r in runs[n].get(a, [])]

    for g in sorted(groups) + ["Tất cả"]:
        members = names if g == "Tất cả" else groups[g]
        for key, label in (("hv", "HV"), ("hvn", "HV chuẩn hoá"), ("igd", "IGD+")):
            cells = []
            for a in algorithms:
                values = [v for v in collect(members, a, key) if math.isfinite(v)]
                cells.append(f"{statistics.mean(values):.3f}" if values else "–")
            lines.append(f"| {g} | {label} | " + " | ".join(cells) + " |")
    lines.append("")

    # ---- other indicators overall ----
    lines += ["## Chỉ số khác (trên tất cả instance và seed)", "",
              "| Thuật toán | Tỉ lệ khả thi | ε (cộng) | #ND | Thời gian chạy (s) | Số lần đánh giá | Điểm vượt giờ đóng depot |",
              "|---|---|---|---|---|---|---|"]
    for a in algorithms:
        rs = [r for n in names for r in runs[n].get(a, [])]
        feasible = sum(1 for r in rs if r["front"])
        eps = [r["eps"] for r in rs if math.isfinite(r["eps"])]
        nd = [len(r["front"]) for r in rs if r["front"]]
        lines.append(f"| {a} | {feasible}/{len(rs)} | {statistics.mean(eps):.3f} | "
                     f"{statistics.mean(nd):.1f} | {statistics.mean(r['runtime'] for r in rs):.1f} | "
                     f"{statistics.mean(r['evaluations'] for r in rs):,.0f} | "
                     f"{sum(r['over_horizon'] for r in rs)} |" if rs else f"| {a} | – |")
    lines.append("")

    # ---- best objective values ----
    lines += ["## Makespan nhỏ nhất và năng lượng nhỏ nhất (trung bình qua seed, chỉ các lần chạy khả thi)", "",
              "| Instance | " + " | ".join(f"{a} T_min / E_min" for a in algorithms) + " |",
              "|---" * (len(algorithms) + 1) + "|"]
    for name in names:
        cells = []
        for a in algorithms:
            rs = [r for r in runs[name].get(a, []) if r["front"]]
            if rs:
                t = statistics.mean(min(p[0] for p in r["front"]) for r in rs)
                e = statistics.mean(min(p[1] for p in r["front"]) for r in rs)
                cells.append(f"{t:.1f} / {e:.2f}")
            else:
                cells.append("–")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines.append("")

    if args.figures and args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        args.figures.mkdir(parents=True, exist_ok=True)
        lines += ["## Hình Pareto front", "",
                  "Mỗi thuật toán vẽ front của lần chạy có HV trung vị (không chọn seed tốt nhất). Đường xám là front tham chiếu.", ""]
        markers = {"PRISM-HGS": "o", "NSGA-II": "s", "NSGA-III": "^", "MOEA/D": "D", "NSALNS": "v"}
        for name in args.plot:
            if name not in runs:
                continue
            fig, ax = plt.subplots(figsize=(5.5, 4))
            ref = references[name]
            if ref:
                ax.step([p[0] for p in ref], [p[1] for p in ref], where="post", color="0.7", lw=2, label="tham chiếu")
            for a in algorithms:
                rs = sorted((r for r in runs[name].get(a, [])), key=lambda r: r["hv"])
                if not rs:
                    continue
                r = rs[len(rs) // 2]
                if r["front"]:
                    pts = sorted(r["front"])
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], marker=markers.get(a, "x"), ms=4,
                            lw=1, label=f"{a} (seed {r['seed']})")
            ax.set_xlabel("makespan (phút)")
            ax.set_ylabel("năng lượng (số pin đầy, 1 = 3.97 kWh)")
            ax.set_title(name)
            ax.legend(fontsize=7)
            fig.tight_layout()
            target = args.figures / f"pareto_{name}.png"
            fig.savefig(target, dpi=130)
            plt.close(fig)
            rel = target.relative_to(args.out.parent) if args.out.parent in target.parents else target
            lines.append(f"![{name}]({rel})")
            lines.append("")

    if args.figures and args.plot and any(r["history"] for n in args.plot if n in runs
                                          for r in runs[n].get(PROPOSED, [])):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 4))
        for name in args.plot:
            if name not in runs or not references.get(name):
                continue
            every = [p for rs in runs[name].values() for r in rs for p in r["front"]]
            lo = [min(p[m] for p in references[name]) for m in range(2)]
            worst = [max(max(p[m] for p in every) - lo[m], 1e-9) for m in range(2)]
            curves = []
            for r in runs[name].get(PROPOSED, []):
                curve = [(h["seconds"], hypervolume_2d([[(p[m] - lo[m]) / worst[m] for m in range(2)]
                                                         for p in h["points"]], [1.1, 1.1]) if h["points"] else 0.0)
                         for h in r["history"]]
                curves.append(curve)
            if curves:
                grid = [5 * k for k in range(13)]
                mean = []
                for t in grid:
                    values = []
                    for curve in curves:
                        past = [v for s, v in curve if s <= t + 1e-6]
                        values.append(past[-1] if past else 0.0)
                    mean.append(statistics.mean(values))
                ax.plot(grid, mean, marker=".", label=name)
        ax.set_xlabel("thời gian (s)")
        ax.set_ylabel("HV của archive PRISM-HGS (trung bình seed)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        target = args.figures / "convergence_prism.png"
        fig.savefig(target, dpi=130)
        plt.close(fig)
        rel = target.relative_to(args.out.parent) if args.out.parent in target.parents else target
        lines += ["## Hội tụ của PRISM-HGS", "",
                  "HV (cùng chuẩn hóa như bảng trên) của archive theo thời gian, trung bình các seed. Baseline không ghi lịch sử nên không có trong hình.", "",
                  f"![hội tụ]({rel})", ""]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines))
    print("\n".join(lines[:12]))
    print(f"... written to {args.out}")


if __name__ == "__main__":
    main()
