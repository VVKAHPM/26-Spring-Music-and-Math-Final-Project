"""Run the full optimization pipeline and save results.

Runs BOTH target sets (T_just and T_all) and prints a side-by-side comparison.
Use --targets to run only one.

Usage:
    python scripts/optimize_tuning.py                     # both (default)
    python scripts/optimize_tuning.py --targets just      # T_just only
    python scripts/optimize_tuning.py --targets all       # T_all only
    python scripts/optimize_tuning.py --lambda-fifth 10   # stricter fifths
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis import analyze_corpus
from src.optimize import optimize, score_all_presets
from src.optimize.loss import _TARGET_LISTS, FIFTH_LOWER, FIFTH_UPPER
from src.tuning import Tuning, write_scl
from src.tuning.tuning import PURE_FIFTH_CENTS, FIFTH_CIRCLE

LABELS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _run_one(W, targets, lambda_fifth, lambda_color, alpha_rpure, seed, maxiter) -> tuple[list, list, dict]:
    presets = score_all_presets(W, lambda_fifth=lambda_fifth, targets=targets,
                                lambda_color=lambda_color, alpha_rpure=alpha_rpure)
    opt = optimize(W, lambda_fifth=lambda_fifth, targets=targets,
                   lambda_color=lambda_color, alpha_rpure=alpha_rpure,
                   seed=seed, maxiter=maxiter)
    return presets, opt


def _print_cents(cents):
    for i, (label, c) in enumerate(zip(LABELS, cents)):
        diff = c - i * 100.0
        sign = "+" if diff >= 0 else ""
        print(f"        {label:<4} {c:>8.2f}  (vs ET: {sign}{diff:.2f}¢)")


def _print_alpha(alpha):
    for i, a in enumerate(alpha):
        f_size = PURE_FIFTH_CENTS - a
        name = f"{FIFTH_CIRCLE[i]}-{FIFTH_CIRCLE[(i+1)%12]}"
        flag = " ***" if f_size < FIFTH_LOWER or f_size > FIFTH_UPPER else ""
        print(f"        {name:<8} alpha={a:>5.2f}¢  → fifth={f_size:>7.2f}¢{flag}")


def main() -> int:
    p = argparse.ArgumentParser(description="巴赫 WTC 律制优化")
    p.add_argument("--targets", choices=["just", "all", "both"], default="both",
                   help="目标集合 (默认 both，同时跑两个)")
    p.add_argument("--lambda-fifth", type=float, default=1.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--maxiter", type=int, default=500)
    p.add_argument("--lambda-color", type=float, default=0.1,
                   help="调性色彩惩罚权重 (默认 0.1)")
    p.add_argument("--rpure-alpha", type=float, default=0.0,
                   help="R_pure 奖励强度 (论文值=10，默认 0=禁用)")
    args = p.parse_args()

    output_dir = Path("data/scl")
    output_dir.mkdir(parents=True, exist_ok=True)

    targets_to_run = ["just", "all"] if args.targets == "both" else [args.targets]
    n_targets_just = sum(len(v) for v in _TARGET_LISTS["just"].values())
    n_targets_all = sum(len(v) for v in _TARGET_LISTS["all"].values())

    print("=" * 72)
    print("  巴赫 WTC 律制优化")
    rpure_str = f"    R_pure α = {args.rpure_alpha}" if args.rpure_alpha > 0 else ""
    print(f"  λ_fifth = {args.lambda_fifth}    λ_color = {args.lambda_color}{rpure_str}")
    print(f"  seed = {args.seed}    maxiter = {args.maxiter}")
    print(f"  T_just: {n_targets_just} 个目标    T_all: {n_targets_all} 个目标")
    print("=" * 72)
    print()

    # ----- 1. W matrix (shared) -----
    print("[1/3] 加载音程统计 (paper 方法)...")
    W = analyze_corpus(method="paper")
    print(f"      W 矩阵: {W.shape[0]}×{W.shape[1]}, 权重和 = {W.sum():.4f}")
    print()

    # ----- 2. Run -----
    results = {}
    for tg in targets_to_run:
        label = f"T_{tg}"
        print(f"[2/3] 运行 {label} ...")
        presets, opt = _run_one(W, tg, args.lambda_fifth, args.lambda_color,
                                args.rpure_alpha, args.seed, args.maxiter)
        results[tg] = (presets, opt)

        # Presets
        print(f"      {'律制':<20} {'总损失':>10} {'数据损失':>10} {'五度惩罚':>10}  M3var")
        print(f"      {'-'*60}")
        for r in presets:
            spread_str = f"{r['color_spread']:>6.1f}" if 'color_spread' in r else "  N/A"
            print(f"      {r['name']:<20} {r['total_loss']:>10.4f} {r['data_loss']:>10.4f} "
                  f"{r['fifth_penalty']:>10.4f}  M3var={spread_str}")
        print()

        # Opt summary
        fifths = [PURE_FIFTH_CENTS - a for a in opt["alpha"]]
        n_wolf = sum(1 for f in fifths if f < FIFTH_LOWER or f > FIFTH_UPPER)
        spread = opt.get('color_spread', 0)
        col_pen = opt.get('color_penalty', 0)
        print(f"      优化结果: loss={opt['loss']:.4f}  data={opt['data_loss']:.4f}  "
              f"fifth={opt['fifth_penalty']:.4f}  M3var={spread:.1f}")
        if args.lambda_color > 0:
            print(f"      调性色彩: spread={spread:.1f}  penalty={col_pen:.4f}  "
                  f"λ_color={args.lambda_color}")
        if n_wolf:
            print(f"      ⚠ {n_wolf} 个五度超出 [{FIFTH_LOWER}, {FIFTH_UPPER}]¢")
        else:
            print(f"      ✓ 所有五度在 [{FIFTH_LOWER}, {FIFTH_UPPER}]¢ 内")
        print()

    # ----- 3. Save & compare -----
    print("[3/3] 保存结果 & 对比")
    print()

    for tg in targets_to_run:
        opt = results[tg][1]
        scl_path = output_dir / f"optimized_v1_{tg}.scl"
        tuning = Tuning(cents=opt["cents"], name=f"optimized_v1_{tg}",
                        description=f"Best-fit WTC (T_{tg}, λ_fifth={args.lambda_fifth}, λ_color={args.lambda_color})")
        write_scl(tuning, scl_path)
        print(f"  T_{tg}: {scl_path}")

    # Comparison table (when both)
    if len(targets_to_run) == 2:
        print()
        print("  " + "=" * 68)
        print("  对比")
        print("  " + "=" * 68)
        print()

        # Preset ranking comparison
        print(f"  {'律制':<20} {'T_just':>10} {'T_all':>10}  {'排名(J/A)':>10}  {'M3var':>6}")
        print(f"  {'-'*62}")
        presets_just = {r["name"]: r for r in results["just"][0]}
        presets_all = {r["name"]: r for r in results["all"][0]}
        for name in ["equal", "lehman2", "werckmeister3", "vallotti", "kirnberger3"]:
            lj = presets_just[name]["total_loss"]
            la = presets_all[name]["total_loss"]
            s = presets_just[name].get("color_spread", 0)
            sorted_just = sorted(presets_just.values(), key=lambda x: x["total_loss"])
            sorted_all = sorted(presets_all.values(), key=lambda x: x["total_loss"])
            rj = [r["name"] for r in sorted_just].index(name) + 1
            ra = [r["name"] for r in sorted_all].index(name) + 1
            print(f"  {name:<20} {lj:>10.4f} {la:>10.4f}  {rj:>5} / {ra:<4}  {s:>6.1f}")

        # Optimized cents comparison
        opt_j = results["just"][1]
        opt_a = results["all"][1]
        print()
        print(f"  优化结果 M3var:     T_just={opt_j.get('color_spread',0):.1f}                        "
              f"T_all={opt_a.get('color_spread',0):.1f}")
        print()
        print(f"  {'音':<4} {'T_just':>10} {'vs ET':>8}  │  {'T_all':>10} {'vs ET':>8}")
        print(f"  {'-'*40}")
        for i in range(12):
            cj = opt_j["cents"][i]
            ca = opt_a["cents"][i]
            et = i * 100.0
            print(f"  {LABELS[i]:<4} {cj:>10.2f} {cj-et:>+8.2f}  │  {ca:>10.2f} {ca-et:>+8.2f}")

        # Alpha comparison
        print()
        print(f"  {'五度':<8} {'T_just α':>8} {'fifth':>8}  │  {'T_all α':>8} {'fifth':>8}")
        print(f"  {'-'*42}")
        for i in range(12):
            aj = opt_j["alpha"][i]
            aa = opt_a["alpha"][i]
            fj = PURE_FIFTH_CENTS - aj
            fa = PURE_FIFTH_CENTS - aa
            name = f"{FIFTH_CIRCLE[i]}-{FIFTH_CIRCLE[(i+1)%12]}"
            wj = "⚠" if fj < FIFTH_LOWER or fj > FIFTH_UPPER else " "
            wa = "⚠" if fa < FIFTH_LOWER or fa > FIFTH_UPPER else " "
            print(f"  {name:<8} {aj:>8.2f} {fj:>8.2f}{wj} │  {aa:>8.2f} {fa:>8.2f}{wa}")

    # Render hint
    print()
    print("=" * 72)
    for tg in targets_to_run:
        print(f"  试听 T_{tg}:")
        print(f"    python scripts/render.py --midi data/midi/wtc1p1.mid \\")
        print(f"        --scl data/scl/optimized_v1_{tg}.scl \\")
        print(f"        --soundfont data/soundfonts/Shin_Harpsichord.sf2 \\")
        print(f"        --output data/output/wtc1p1_{tg}.wav --a4 415")
    print("=" * 72)

    return 0


if __name__ == "__main__":
    sys.exit(main())
