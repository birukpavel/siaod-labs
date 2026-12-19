"""Общие условия экспериментов с поиском и хешированием."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

DATA = Path("data/generated")


def expect(condition, message):
    """Проверка сохраняется в режиме python -O."""
    if not condition:
        raise ValueError(message)


def options():
    """Проверить паспорт данных до запуска эксперимента."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    expect(manifest["variant"] == args.variant, "Чужой вариант")
    expect(manifest["seed"] == 30 + args.variant, "Неверный seed")
    return manifest["seed"], args.check


def measure(action, count=1):
    """Медиана пяти серий после прогрева, мкс на операцию."""
    action()
    samples = []
    for _ in range(5):
        start = perf_counter_ns()
        action()
        samples.append(perf_counter_ns() - start)
    return median(samples) / (1000 * count)


def save(folder, rows):
    """Сохранить числа, по которым построены графики."""
    with (folder / "results.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerows(rows)
