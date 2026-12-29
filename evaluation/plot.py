"""Draw the saved results of one or more finished experiments. Makes no API calls.

    uv run python -m evaluation.plot R03
    uv run python -m evaluation.plot R03 R04 R05    # side by side, 3 at most

evaluation/run.py calls this by itself when an experiment finishes.
"""

import csv
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to a file, no window needed
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent.parent
TABLE = ROOT / "notes" / "deney-tablosu.csv"
PLOTS = Path(__file__).parent / "plots"

COLORS = ["#257de0", "#f47230", "#00b894"]  # told apart by color-blind readers too
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

# metric in the results file, panel title, lowest and highest possible value, label format
PANELS = [
    ("accuracy", "Accuracy (1 to 5)", 1, 5, "{:.2f}"),
    ("doc_recall", "Doc recall (% of needed documents found)", 0, 100, "{:.0f}"),
    ("mrr", "MRR (1 = answer keyword in first chunk)", 0, 1, "{:.2f}"),
]
# nDCG and completeness are left out: in R03 they moved together with MRR and accuracy (correlation 0.99 and 1.00)


def load_runs(run_ids):
    """Return {run_id: (config_name, questions)} using the results file named in the experiment table."""
    with open(TABLE, encoding="utf-8", newline="") as f:
        table = {row["run_id"]: row for row in csv.DictReader(f)}
    runs = {}
    for run_id in run_ids:
        if run_id not in table:
            sys.exit(f"{run_id} is not in {TABLE.name}")
        if not table[run_id]["results_json"]:
            sys.exit(f"{run_id} has no finished results yet")
        results = json.loads((ROOT / table[run_id]["results_json"]).read_text(encoding="utf-8"))
        runs[run_id] = (table[run_id]["config_name"], results["questions"])
    return runs


def average(questions, category, metric):
    """Average of one metric in one category. None when it was not measured (no_answer has no documents to find)."""
    values = [q[metric] for q in questions if category in ("ALL", q["category"]) and q[metric] is not None]
    return sum(values) / len(values) if values else None


def draw(runs, path):
    first = next(iter(runs.values()))[1]
    # Weakest category of the first run on top, the overall average apart at the bottom
    categories = sorted({q["category"] for q in first}, key=lambda c: average(first, c, "accuracy")) + ["ALL"]
    positions = list(range(len(categories) - 1)) + [len(categories) - 0.5]
    counts = [sum(category in ("ALL", q["category"]) for q in first) for category in categories]
    height = 0.6 / len(runs)

    fig, axes = plt.subplots(1, len(PANELS), figsize=(5.2 * len(PANELS), 1.6 + 0.45 * len(categories) * (1 + 0.35 * (len(runs) - 1))), sharey=True)
    for ax, (metric, title, low, high, label) in zip(axes, PANELS):
        for number, (run_id, (name, questions)) in enumerate(runs.items()):
            for position, category in zip(positions, categories):
                value = average(questions, category, metric)
                y = position + (number - (len(runs) - 1) / 2) * height
                if value is None:
                    if average(questions, "ALL", metric) is None:  # an experiment without RAG searches nothing
                        ax.text(low, y, " no search", va="center", fontsize=9, color=MUTED)
                    elif number == 0:
                        ax.text(low, position, " nothing to find", va="center", fontsize=9, color=MUTED)
                    continue
                ax.barh(y, value - low, left=low, height=height * 0.9, color=COLORS[number], zorder=2)
                ax.text(value, y, " " + label.format(value), va="center", fontsize=9, color=TEXT)
        ax.set_title(title, loc="left", fontsize=11, color=TEXT)
        ax.set_xlim(low, high + (high - low) * 0.1)
        ax.set_xticks([low + (high - low) * step / 4 for step in range(5)])
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        ax.tick_params(length=0, colors=MUTED)
        ax.spines[:].set_visible(False)

    axes[0].set_yticks(positions, [f"{category} ({count})" for category, count in zip(categories, counts)], color=TEXT)
    axes[0].invert_yaxis()
    names = [f"{run_id} {name}" for run_id, (name, _) in runs.items()]
    if len(runs) > 1:
        handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[number]) for number in range(len(runs))]
        fig.legend(handles, names, loc="upper right", ncols=len(runs), frameon=False, fontsize=10)
    fig.suptitle(names[0] if len(runs) == 1 else "Experiments side by side", x=0.01, ha="left", fontsize=13, color=TEXT)
    fig.text(0.01, 0.01, "Number of questions in brackets. In small groups one question moves the average a lot.",
             fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 0.98))
    path.parent.mkdir(exist_ok=True)
    fig.savefig(path, dpi=160, facecolor="white")
    plt.close(fig)


def with_previous(run_id):
    """Return the finished experiments above this one in the table (the closest ones) and the experiment itself."""
    with open(TABLE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    position = [row["run_id"] for row in rows].index(run_id)
    finished = [row["run_id"] for row in rows[:position] if row["results_json"]]
    return finished[-(len(COLORS) - 1):] + [run_id]


def show(run_ids):
    """Draw the experiments, save the picture and open it (macOS only)."""
    path = PLOTS / f"{'_'.join(run_ids)}.png"
    draw(load_runs(run_ids), path)
    print(f"Saved: {path.relative_to(ROOT)}")
    if sys.platform == "darwin":
        subprocess.run(["open", path], check=False)


def main():
    run_ids = sys.argv[1:]
    if not 1 <= len(run_ids) <= len(COLORS):
        sys.exit("Usage: uv run python -m evaluation.plot R03 [R04 R05]")
    show(run_ids)


if __name__ == "__main__":
    main()
