"""Compare separate chaining and linear probing lookup costs."""

import csv
import random
import sys
from dataclasses import dataclass
from math import ceil, floor, log10
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


CAPACITY = 4093
REPETITIONS = 10
RANDOM_SEED = 20261128
LOADS = tuple(step / 10 for step in range(1, 10))
OUTPUT_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Result:
    target_load: float
    actual_load: float
    entries: int
    chain_success_average: float
    chain_success_theory: float
    chain_failure_average: float
    chain_failure_theory: float
    linear_success_average: float
    linear_success_theory: float
    linear_failure_average: float
    linear_failure_theory: float


def _random_url(rng: random.Random, path: str) -> str:
    return f"https://example.com/{path}/{rng.getrandbits(128):032x}"


def run_experiment() -> list[Result]:
    """Measure successful and unsuccessful lookups in ten seeded trials."""
    rng = random.Random(RANDOM_SEED)
    results: list[Result] = []

    for load_step, target_load in enumerate(LOADS, start=1):
        entries = int(CAPACITY * target_load + 0.5)
        actual_load = entries / CAPACITY
        totals = [0, 0, 0, 0]

        for repetition in range(REPETITIONS):
            keys = [
                _random_url(rng, f"key/{load_step}/{repetition}/{index}")
                for index in range(entries)
            ]
            absent_keys = [
                _random_url(rng, f"missing/{load_step}/{repetition}/{index}")
                for index in range(entries)
            ]
            chaining: HashTable[str] = HashTable(
                capacity=CAPACITY,
                max_load=None,
            )
            linear: LinearProbingTable[str] = LinearProbingTable(
                capacity=CAPACITY
            )

            for key in keys:
                chaining.put(key, key)
                linear.put(key, key)

            for key in keys:
                chaining.get(key)
                totals[0] += chaining.last_probe_count / entries
                linear.get(key)
                totals[2] += linear.last_probe_count / entries

            for key in absent_keys:
                if chaining.contains(key):
                    raise RuntimeError("generated unsuccessful query is present")
                totals[1] += chaining.last_probe_count / entries
                if linear.contains(key):
                    raise RuntimeError("generated unsuccessful query is present")
                totals[3] += linear.last_probe_count / entries

        results.append(
            Result(
                target_load=target_load,
                actual_load=actual_load,
                entries=entries,
                chain_success_average=totals[0] / REPETITIONS,
                chain_success_theory=1 + actual_load / 2,
                chain_failure_average=totals[1] / REPETITIONS,
                chain_failure_theory=actual_load,
                linear_success_average=totals[2] / REPETITIONS,
                linear_success_theory=(1 + 1 / (1 - actual_load)) / 2,
                linear_failure_average=totals[3] / REPETITIONS,
                linear_failure_theory=(1 + 1 / (1 - actual_load) ** 2) / 2,
            )
        )

    return results


def _write_csv(results: list[Result], path: Path) -> None:
    columns = (
        "target_load",
        "actual_load",
        "capacity",
        "random_seed",
        "repetitions",
        "entries_per_repetition",
        "chaining_success_measured_nodes",
        "chaining_success_theory_nodes",
        "chaining_failure_measured_nodes",
        "chaining_failure_theory_nodes",
        "linear_success_measured_slots",
        "linear_success_theory_slots",
        "linear_failure_measured_slots",
        "linear_failure_theory_slots",
    )
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(columns)
        for result in results:
            writer.writerow(
                (
                    f"{result.target_load:.1f}",
                    f"{result.actual_load:.6f}",
                    CAPACITY,
                    RANDOM_SEED,
                    REPETITIONS,
                    result.entries,
                    f"{result.chain_success_average:.6f}",
                    f"{result.chain_success_theory:.6f}",
                    f"{result.chain_failure_average:.6f}",
                    f"{result.chain_failure_theory:.6f}",
                    f"{result.linear_success_average:.6f}",
                    f"{result.linear_success_theory:.6f}",
                    f"{result.linear_failure_average:.6f}",
                    f"{result.linear_failure_theory:.6f}",
                )
            )


def _write_svg(results: list[Result], path: Path) -> None:
    width, height = 1200, 720
    left, right, top, bottom = 100, 40, 120, 85
    plot_width = width - left - right
    plot_height = height - top - bottom
    series = (
        (
            "Chaining success measured",
            "#1769aa",
            None,
            [result.chain_success_average for result in results],
        ),
        (
            "Chaining success theory",
            "#1769aa",
            "6 4",
            [result.chain_success_theory for result in results],
        ),
        (
            "Chaining failure measured",
            "#c43c35",
            None,
            [result.chain_failure_average for result in results],
        ),
        (
            "Chaining failure theory",
            "#c43c35",
            "6 4",
            [result.chain_failure_theory for result in results],
        ),
        (
            "Linear success measured",
            "#27864b",
            None,
            [result.linear_success_average for result in results],
        ),
        (
            "Linear success theory",
            "#27864b",
            "6 4",
            [result.linear_success_theory for result in results],
        ),
        (
            "Linear failure measured",
            "#8b4ca8",
            None,
            [result.linear_failure_average for result in results],
        ),
        (
            "Linear failure theory",
            "#8b4ca8",
            "6 4",
            [result.linear_failure_theory for result in results],
        ),
    )
    all_values = [value for _, _, _, values in series for value in values]
    minimum = min(all_values)
    maximum = max(all_values)
    if minimum <= 0:
        raise ValueError("logarithmic chart requires positive lookup costs")
    y_min = minimum * 0.8
    y_max = maximum * 1.1
    log_y_min = log10(y_min)
    log_y_max = log10(y_max)

    def x_position(load: float) -> float:
        return left + load * plot_width

    def y_position(value: float) -> float:
        scale = (log_y_max - log10(value)) / (log_y_max - log_y_min)
        return top + scale * plot_height

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>Measured and theoretical hash table lookup costs</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="600" y="30" text-anchor="middle" font-family="sans-serif" '
        'font-size="20">Chaining and linear probing lookup costs</text>',
    ]

    for index, (label, color, dash, _) in enumerate(series):
        column, row = index % 4, index // 4
        legend_x = left + column * 270
        legend_y = 58 + row * 25
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        svg.append(
            f'<line x1="{legend_x}" y1="{legend_y}" '
            f'x2="{legend_x + 24}" y2="{legend_y}" stroke="{color}" '
            f'stroke-width="3"{dash_attr}/>'
        )
        svg.append(
            f'<text x="{legend_x + 30}" y="{legend_y + 4}" '
            f'font-family="sans-serif" font-size="12">{label}</text>'
        )

    first_tick = floor(log_y_min)
    last_tick = ceil(log_y_max)
    for exponent in range(first_tick, last_tick + 1):
        tick = 10**exponent
        if not y_min <= tick <= y_max:
            continue
        y = y_position(tick)
        svg.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{width - right}" '
            f'y2="{y:.2f}" stroke="#dddddd" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" '
            f'font-family="sans-serif" font-size="12">{tick:g}</text>'
        )

    for tick in range(11):
        load = tick / 10
        x = x_position(load)
        svg.append(
            f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" '
            f'y2="{height - bottom}" stroke="#eeeeee" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{x:.2f}" y="{height - bottom + 22}" '
            f'text-anchor="middle" font-family="sans-serif" '
            f'font-size="12">{load:.1f}</text>'
        )

    svg.extend(
        (
            f'<line x1="{left}" y1="{top}" x2="{left}" '
            f'y2="{height - bottom}" stroke="#333333"/>',
            f'<line x1="{left}" y1="{height - bottom}" '
            f'x2="{width - right}" y2="{height - bottom}" stroke="#333333"/>',
            f'<text x="{left + plot_width / 2:.2f}" y="{height - 20}" '
            'text-anchor="middle" font-family="sans-serif" font-size="14">'
            'Load factor (α)</text>',
            f'<text x="22" y="{top + plot_height / 2:.2f}" '
            f'transform="rotate(-90 22 {top + plot_height / 2:.2f})" '
            'text-anchor="middle" font-family="sans-serif" font-size="14">'
            'Average nodes / slots inspected (log scale)</text>',
        )
    )

    for _, color, dash, values in series:
        points = " ".join(
            f"{x_position(result.target_load):.2f},"
            f"{y_position(value):.2f}"
            for result, value in zip(results, values)
        )
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        svg.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2"{dash_attr}/>'
        )
        if dash is None:
            for result, value in zip(results, values):
                svg.append(
                    f'<circle cx="{x_position(result.target_load):.2f}" '
                    f'cy="{y_position(value):.2f}" r="2.5" fill="{color}"/>'
                )

    svg.append("</svg>")
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")


def _print_table(results: list[Result]) -> None:
    print(
        "load | entries | chaining success measured/theory "
        "| chaining failure measured/theory "
        "| linear success measured/theory | linear failure measured/theory"
    )
    for result in results:
        print(
            f"{result.actual_load:4.1%} | {result.entries:7d} | "
            f"{result.chain_success_average:6.3f} / "
            f"{result.chain_success_theory:6.3f} | "
            f"{result.chain_failure_average:6.3f} / "
            f"{result.chain_failure_theory:6.3f} | "
            f"{result.linear_success_average:6.3f} / "
            f"{result.linear_success_theory:6.3f} | "
            f"{result.linear_failure_average:6.3f} / "
            f"{result.linear_failure_theory:6.3f}"
        )


def main() -> None:
    results = run_experiment()
    _print_table(results)
    csv_path = OUTPUT_DIR / "compare_results.csv"
    svg_path = OUTPUT_DIR / "compare.svg"
    _write_csv(results, csv_path)
    _write_svg(results, svg_path)
    print(f"\nSaved {csv_path}")
    print(f"Saved {svg_path}")


if __name__ == "__main__":
    main()
