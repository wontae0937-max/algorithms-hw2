"""Measure separate-chaining lookup costs at several load factors."""

import csv
import random
import sys
from dataclasses import dataclass
from math import ceil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.hash_table import HashTable


CAPACITY = 4093
FIRST_LOAD_STEP = 1
LAST_LOAD_STEP = 16
FAILURE_TRIALS = 10_000
RANDOM_SEED = 20261128
OUTPUT_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Result:
    target_load: float
    actual_load: float
    entries: int
    successful_average: float
    successful_theory: float
    failed_average: float
    failed_theory: float


def _random_url(rng: random.Random) -> str:
    return f"https://example.com/{rng.getrandbits(128):032x}"


def run_experiment() -> list[Result]:
    """Measure all stored URLs and random absent URLs at each target load."""
    rng = random.Random(RANDOM_SEED)
    table: HashTable[str] = HashTable(capacity=CAPACITY, max_load=None)
    keys: list[str] = []
    results: list[Result] = []

    for step in range(FIRST_LOAD_STEP, LAST_LOAD_STEP + 1):
        target_load = step / 4
        target_entries = int(CAPACITY * target_load + 0.5)
        while len(keys) < target_entries:
            url = _random_url(rng)
            if table.contains(url):
                continue
            table.put(url, url)
            keys.append(url)

        successful_probes = 0
        for url in keys:
            table.get(url)
            successful_probes += table.last_probe_count
        successful_average = successful_probes / len(keys)

        failed_probes = 0
        for _ in range(FAILURE_TRIALS):
            while True:
                url = _random_url(rng)
                if not table.contains(url):
                    failed_probes += table.last_probe_count
                    break
        failed_average = failed_probes / FAILURE_TRIALS

        actual_load = len(keys) / CAPACITY
        results.append(
            Result(
                target_load=target_load,
                actual_load=actual_load,
                entries=len(keys),
                successful_average=successful_average,
                successful_theory=1 + actual_load / 2,
                failed_average=failed_average,
                failed_theory=actual_load,
            )
        )

    return results


def _write_csv(results: list[Result], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            (
                "target_load",
                "actual_load",
                "entries",
                "successful_average_nodes",
                "successful_theory_nodes",
                "failed_average_nodes",
                "failed_theory_nodes",
            )
        )
        for result in results:
            writer.writerow(
                (
                    f"{result.target_load:.2f}",
                    f"{result.actual_load:.6f}",
                    result.entries,
                    f"{result.successful_average:.6f}",
                    f"{result.successful_theory:.6f}",
                    f"{result.failed_average:.6f}",
                    f"{result.failed_theory:.6f}",
                )
            )


def _write_svg(results: list[Result], path: Path) -> None:
    width, height = 1000, 620
    left, right, top, bottom = 85, 35, 75, 75
    plot_width = width - left - right
    plot_height = height - top - bottom
    series = (
        (
            "Success measured",
            "#1769aa",
            [result.successful_average for result in results],
        ),
        (
            "Success theory",
            "#64a6d9",
            [result.successful_theory for result in results],
        ),
        (
            "Failure measured",
            "#c43c35",
            [result.failed_average for result in results],
        ),
        (
            "Failure theory",
            "#e58b86",
            [result.failed_theory for result in results],
        ),
    )
    maximum = max(
        max(
            result.successful_average,
            result.successful_theory,
            result.failed_average,
            result.failed_theory,
        )
        for result in results
    )
    y_max = max(1, ceil(maximum * 1.15))

    def x_position(load: float) -> float:
        return left + load / 4 * plot_width

    def y_position(value: float) -> float:
        return top + (y_max - value) / y_max * plot_height

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        "<title>Measured and theoretical hash table probe counts</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="500" y="30" text-anchor="middle" font-family="sans-serif" '
        'font-size="20">Hash table probes by load factor</text>',
    ]

    for index, (label, color, _) in enumerate(series):
        legend_x = left + index * 215
        svg.append(
            f'<line x1="{legend_x}" y1="53" x2="{legend_x + 24}" y2="53" '
            f'stroke="{color.strip()}" stroke-width="3"/>'
        )
        svg.append(
            f'<text x="{legend_x + 30}" y="57" font-family="sans-serif" '
            f'font-size="12">{label}</text>'
        )

    for tick in range(y_max + 1):
        y = y_position(tick)
        svg.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{width - right}" y2="{y:.2f}" '
            'stroke="#dddddd" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" '
            f'font-family="sans-serif" font-size="12">{tick}</text>'
        )

    for half_step in range(9):
        load = half_step / 2
        x = x_position(load)
        svg.append(
            f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{height - bottom}" '
            'stroke="#eeeeee" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{x:.2f}" y="{height - bottom + 22}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="12">{load:.1f}</text>'
        )

    svg.extend(
        (
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" '
            'stroke="#333333"/>',
            f'<line x1="{left}" y1="{height - bottom}" x2="{width - right}" '
            f'y2="{height - bottom}" stroke="#333333"/>',
            f'<text x="{left + plot_width / 2:.2f}" y="{height - 20}" '
            'text-anchor="middle" font-family="sans-serif" font-size="14">'
            'Load factor (alpha)</text>',
            f'<text x="20" y="{top + plot_height / 2:.2f}" '
            'transform="rotate(-90 20 '
            f'{top + plot_height / 2:.2f})" text-anchor="middle" '
            'font-family="sans-serif" font-size="14">Average nodes inspected</text>',
        )
    )

    for _, color, values in series:
        points = " ".join(
            f"{x_position(result.actual_load):.2f},"
            f"{y_position(value):.2f}"
            for result, value in zip(results, values)
        )
        svg.append(
            f'<polyline points="{points}" fill="none" stroke="{color.strip()}" '
            'stroke-width="2"/>'
        )
        for result, value in zip(results, values):
            svg.append(
                f'<circle cx="{x_position(result.actual_load):.2f}" '
                f'cy="{y_position(value):.2f}" r="2.5" '
                f'fill="{color.strip()}"/>'
            )

    svg.append("</svg>")
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")


def _print_table(results: list[Result]) -> None:
    print(
        "target α | actual α | entries | success measured/theory "
        "| failure measured/theory"
    )
    for result in results:
        print(
            f"{result.target_load:8.2f} | {result.actual_load:8.4f} "
            f"| {result.entries:7d} | {result.successful_average:7.3f} / "
            f"{result.successful_theory:7.3f} | {result.failed_average:7.3f} / "
            f"{result.failed_theory:7.3f}"
        )


def main() -> None:
    results = run_experiment()
    _print_table(results)
    csv_path = OUTPUT_DIR / "results.csv"
    svg_path = OUTPUT_DIR / "results.svg"
    _write_csv(results, csv_path)
    _write_svg(results, svg_path)
    print(f"\nSaved {csv_path}")
    print(f"Saved {svg_path}")


if __name__ == "__main__":
    main()
