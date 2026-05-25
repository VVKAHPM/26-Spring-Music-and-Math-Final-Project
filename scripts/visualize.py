"""Visualize temperament differences — Jos De Bie style (ISMIR 2025, Figure 2).

Each subplot shows one interval type (P5, M3, m3, M2, m2) as a function of
root pitch class.  Lines = different tunings, dashed lines = just targets.
Also generates a cent-deviation-from-ET signature plot.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis import analyze_corpus
from src.optimize import optimize
from src.tuning.presets import PRESETS
from src.tuning.tuning import PURE_FIFTH_CENTS

LABELS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
OUT = Path("data/output")
OUT.mkdir(parents=True, exist_ok=True)

# Tuning definitions — each gets a name, color, and cent values
TUNING_COLORS = {
    "opt (T_just)":   "#222222",
    "equal":          "#888888",
    "lehman2":        "#e41a1c",
    "werckmeister3":  "#377eb8",
    "kirnberger3":    "#4daf4a",
    "vallotti":       "#984ea3",
}

# Interval types to plot: (semitone_distance, label, just_targets_cents)
INTERVALS = [
    (7,  "P5",  [PURE_FIFTH_CENTS]),
    (4,  "M3",  [386.31, 407.82]),
    (3,  "m3",  [315.64]),
    (2,  "M2",  [203.91, 182.40]),
    (1,  "m2",  [111.73]),
]


def _interval_sizes(cents, sd):
    return [(cents[(r + sd) % 12] - cents[r]) % 1200 for r in range(12)]


def _load_tunings():
    W = analyze_corpus(method="paper")
    opt = optimize(W, lambda_fifth=1.0, targets="just", lambda_color=0.1, seed=42)
    tunings = {"opt (T_just)": np.array(opt["cents"])}
    for name in ["equal", "lehman2", "werckmeister3", "kirnberger3", "vallotti"]:
        tunings[name] = np.array(PRESETS[name]().cents)
    return tunings


def fig_jos_de_bie():
    """Multi-panel plot: one interval type per row, roots on x-axis,
    cent values on y-axis.  Modeled on ISMIR 2025 Figure 2."""
    tunings = _load_tunings()

    fig, axes = plt.subplots(len(INTERVALS), 1, figsize=(14, 12), sharex=True)
    x = np.arange(12)

    for ax, (sd, label, targets) in zip(axes, INTERVALS):
        # Just-target dashed lines
        for t in targets:
            ax.axhline(t, color="#4daf4a", linewidth=0.8, linestyle="--", alpha=0.7)

        for name, cents in tunings.items():
            sizes = _interval_sizes(cents, sd)
            color = TUNING_COLORS[name]
            lw = 2.2 if name == "opt (T_just)" else 1.2
            alpha = 1.0 if name == "opt (T_just)" else 0.75
            zorder = 5 if name == "opt (T_just)" else 3
            ax.plot(x, sizes, "o-", color=color, linewidth=lw, markersize=5,
                    alpha=alpha, label=name, zorder=zorder)

        ax.set_ylabel(f"{label} (cents)")
        ax.set_title(f"{label}  (sd={sd})", loc="left", fontsize=11, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(LABELS)

    axes[0].legend(fontsize=8, ncol=3, loc="upper right")
    fig.suptitle("Interval sizes by root — Jos De Bie style comparison",
                 fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "jos_de_bie.png", dpi=150)
    plt.close(fig)
    print("  Saved: data/output/jos_de_bie.png")


def fig_deviation_signature():
    """Cent deviation from ET — the 'fingerprint' of each temperament."""
    tunings = _load_tunings()

    fig, ax = plt.subplots(figsize=(14, 5))
    x = np.arange(12)

    for name, cents in tunings.items():
        devs = cents - x * 100.0  # deviation from equal temperament
        color = TUNING_COLORS[name]
        lw = 2.2 if name == "opt (T_just)" else 1.2
        alpha = 1.0 if name == "opt (T_just)" else 0.7
        zorder = 5 if name == "opt (T_just)" else 3
        ax.plot(x, devs, "o-", color=color, linewidth=lw, markersize=7,
                alpha=alpha, label=name, zorder=zorder)

    ax.axhline(0, color="gray", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(LABELS)
    ax.set_ylabel("deviation from ET (cents)")
    ax.set_title("Temperament signatures: deviation from equal temperament")
    ax.legend(fontsize=8, ncol=3, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "deviation_signature.png", dpi=150)
    plt.close(fig)
    print("  Saved: data/output/deviation_signature.png")


def fig_m3_highlight():
    """Clean bar chart showing only M3 deviations, sorted by root frequency."""
    tunings = _load_tunings()
    W = analyze_corpus(method="paper")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Left: M3 deviation bar chart
    x = np.arange(12)
    width = 0.14
    just_m3 = 386.31
    for i, (name, cents) in enumerate(tunings.items()):
        devs = [m - just_m3 for m in _interval_sizes(cents, 4)]
        color = TUNING_COLORS[name]
        alpha = 1.0 if name == "opt (T_just)" else 0.75
        ax1.bar(x + i * width, devs, width, label=name, color=color, alpha=alpha)
    ax1.axhline(0, color="#4daf4a", linewidth=0.8, linestyle="--")
    ax1.axhline(400 - just_m3, color="gray", linewidth=0.5, linestyle="--")
    ax1.set_xticks(x + width * 2.5)
    ax1.set_xticklabels(LABELS)
    ax1.set_ylabel("deviation from pure M3 (cents)")
    ax1.set_title("Major-third deviation (386.31¢ = 5/4)")
    ax1.legend(fontsize=7, ncol=2)

    # Right: M3 deviation sorted by W weight
    m3_weights = {r: W[r, 4] for r in range(12)}
    sorted_roots = sorted(range(12), key=lambda r: m3_weights[r], reverse=True)
    opt_cents = tunings["opt (T_just)"]
    opt_devs = [_interval_sizes(opt_cents, 4)[r] - just_m3 for r in sorted_roots]
    eq_devs = [400 - just_m3] * 12
    l2_devs = [_interval_sizes(tunings["lehman2"], 4)[r] - just_m3 for r in sorted_roots]
    w_vals = [m3_weights[r] for r in sorted_roots]

    x2 = np.arange(12)
    ax2.bar(x2 - 0.25, eq_devs, 0.25, label="equal", color="#888888")
    ax2.bar(x2, l2_devs, 0.25, label="lehman2", color="#e41a1c")
    ax2.bar(x2 + 0.25, opt_devs, 0.25, label="opt (T_just)", color="#222222")
    ax2.axhline(0, color="#4daf4a", linewidth=0.8, linestyle="--")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([LABELS[r] for r in sorted_roots])
    ax2.set_ylabel("deviation from pure M3 (cents)")
    ax2.set_title("M3 deviation — sorted by W weight (high→low)")
    ax2.legend(fontsize=7)
    # Add weight annotation
    for i, (r, w) in enumerate(zip(sorted_roots, w_vals)):
        ax2.text(i, 22, f"w={w:.3f}", ha="center", fontsize=6, color="gray")

    fig.tight_layout()
    fig.savefig(OUT / "m3_highlight.png", dpi=150)
    plt.close(fig)
    print("  Saved: data/output/m3_highlight.png")


def fig_w_heatmap():
    """Compact W matrix heatmap."""
    W = analyze_corpus(method="paper")
    W_show = W[:, 1:]  # drop unison
    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(W_show, cmap="YlOrRd", aspect="auto")
    for r in range(12):
        for sdi in range(11):
            v = W[r, sdi + 1]
            if v > 0.006:
                ax.text(sdi, r, f"{v:.3f}", ha="center", va="center", fontsize=6.5)
    ax.set_xticks(range(11))
    ax.set_xticklabels([str(s) for s in range(1, 12)])
    ax.set_yticks(range(12))
    ax.set_yticklabels(LABELS)
    ax.set_xlabel("semitone distance"); ax.set_ylabel("root pitch class")
    ax.set_title("W[root, sd] — interval weight matrix")
    fig.colorbar(im, ax=ax, shrink=0.82).set_label("weight")
    fig.tight_layout()
    fig.savefig(OUT / "w_heatmap.png", dpi=150)
    plt.close(fig)
    print("  Saved: data/output/w_heatmap.png")


def main() -> int:
    print("Generating visualizations...\n")
    fig_jos_de_bie()
    fig_deviation_signature()
    fig_m3_highlight()
    fig_w_heatmap()
    print("\nDone. All figures in data/output/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
