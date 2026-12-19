"""Проверки и воспроизводимый эксперимент для ЛР 4."""

import argparse
from collections import Counter
import json
from operator import itemgetter
from pathlib import Path
import platform
import random
from statistics import median
from time import perf_counter

import matplotlib.pyplot as plt

from lab03.lab03_sorts import quick_sort, require
from lab04.sorts import (
    MAX_COUNTING_BUCKETS,
    build_max_heap,
    counting_sort,
    heap_sort,
    merge_sort,
    radix_sort_lsd,
    stable_counting_pass,
)

plt.switch_backend("Agg")

SIZES = (1_000, 3_000, 10_000, 30_000, 100_000)
REPEATS = 5
ALGORITHMS = {
    "MergeSort": merge_sort,
    "CountingSort": counting_sort,
    "RadixSort LSD": radix_sort_lsd,
    "HeapSort": heap_sort,
    "QuickSort (ЛР 3)": quick_sort,
    "sorted()": sorted,
}
PLOT_COLORS = dict(
    zip(
        ALGORITHMS,
        ("tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple", "tab:brown"),
    )
)
DISTRIBUTIONS = {
    "random_wide": "Случайный, широкий диапазон",
    "random_small": "Случайный, узкий диапазон",
    "sorted": "Упорядоченный",
    "reversed": "Обратный порядок",
    "almost_sorted": "Почти упорядоченный",
}


def make_datasets(rng, n):
    """Распределения и порядок вызовов RNG из заготовки КИМ-04."""
    almost = list(range(n))
    for _ in range(max(1, n // 100)):
        i, j = rng.randrange(n), rng.randrange(n)
        almost[i], almost[j] = almost[j], almost[i]
    return {
        "random_wide": [rng.randint(0, 10**9) for _ in range(n)],
        "random_small": [rng.randint(0, 100) for _ in range(n)],
        "sorted": list(range(n)),
        "reversed": list(range(n, 0, -1)),
        "almost_sorted": almost,
    }


def run_sort(name, data, seed):
    """Вернуть результат с учётом разных контрактов сортировок."""
    sort = ALGORITHMS[name]
    if name == "QuickSort (ЛР 3)":
        return sort(data, random.Random(seed))[0]
    if name == "HeapSort":
        sort(data)
        return data
    return sort(data)


def check_numeric(seed):
    """Граничные случаи, инварианты и сравнение с эталоном."""
    rng = random.Random(seed)
    cases = [[], [7], [0], [5] * 80, [-7] * 9, list(range(80)), list(range(80, 0, -1))]
    cases += [[100, -99, 0, 11, -9, 99, 10], [10**9, -(10**9), -1, 0, 10**9]]
    cases += [
        [rng.randint(-999, 999) for _ in range(rng.randrange(81))] for _ in range(500)
    ]
    for values in cases:
        expected = sorted(values)
        counts = Counter(values)
        for name in ALGORITHMS:
            if (
                name == "CountingSort"
                and values
                and max(values) - min(values) + 1 > MAX_COUNTING_BUCKETS
            ):
                continue
            data = list(values)
            result = run_sort(name, data, seed)
            require(
                all(x <= y for x, y in zip(result, result[1:])),
                f"{name}: нарушен порядок",
            )
            require(Counter(result) == counts, f"{name}: нарушен состав элементов")
            require(result == expected, f"{name}: расхождение с sorted()")
            require(
                data == (expected if name == "HeapSort" else values),
                f"{name}: нарушен контракт входа",
            )
    print(
        f"  сортировки: OK ({len(cases)} входов, широкий диапазон CountingSort проверен отдельно)"
    )


def check_stability(seed):
    """Стабильность целых алгоритмов и отдельного поразрядного прохода."""
    rng = random.Random(seed)
    key = itemgetter(0)
    for _ in range(100):
        values = [(rng.randint(-15, 15), i) for i in range(rng.randrange(81))]
        expected = sorted(values, key=key)
        for sort in (merge_sort, counting_sort, radix_sort_lsd):
            require(
                sort(values, key=key) == expected,
                f"{sort.__name__}: порядок равных нарушен",
            )
        got = stable_counting_pass(values, lambda value: key(value) % 10, 10)
        require(
            got == sorted(values, key=lambda value: key(value) % 10),
            "Проход по цифре нестабилен",
        )
    original = [(1, 0), (1, 1)]
    values = list(original)
    heap_sort(values, key=key)
    require(values == original[::-1], "Контрпример к стабильности HeapSort")
    print(
        "  стабильность: OK (100 массивов пар, отдельный разряд, контрпример для кучи)"
    )


def check_structure():
    """Граница CountingSort, свойство max-кучи и контракт in-place."""
    try:
        counting_sort([0, MAX_COUNTING_BUCKETS])
    except ValueError:
        pass
    else:
        raise ValueError("CountingSort должен отклонять слишком широкий диапазон")

    original = [-2, 7, 3, 3, 9, 0, -11, 4, 6, 2]
    data = list(original)
    build_max_heap(data)
    require(Counter(data) == Counter(original), "Куча изменила состав элементов")
    require(
        all(data[(i - 1) // 2] >= data[i] for i in range(1, len(data))),
        "Нарушен инвариант max-кучи",
    )
    require(
        heap_sort(data) is None and data == sorted(original),
        "Нарушен контракт HeapSort in-place",
    )
    print("  диапазон CountingSort и инвариант кучи: OK")


def load_seed(variant):
    """Сверить вариант и seed с паспортом репозитория."""
    manifest_path = Path(__file__).resolve().parents[1] / "data/generated/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    seed = 30 + variant
    if (manifest["variant"], manifest["seed"]) != (variant, seed):
        raise SystemExit(
            f"Паспорт данных не соответствует варианту {variant} и seed {seed}"
        )
    return seed


def benchmark(name, values, expected, seed):
    """Прогрев и пять повторов, подготовка и проверка результата вне таймера."""
    times = []
    for _ in range(REPEATS + 1):
        data = list(values)
        start = perf_counter()
        result = run_sort(name, data, seed)
        times.append(perf_counter() - start)
        require(result == expected, f"{name}: неверный результат на данных варианта")
    return median(times[1:])


def measure(seed):
    """Измерить шесть алгоритмов на пяти распределениях и пяти размерах."""
    rng = random.Random(seed)
    results = []
    for n in SIZES:
        for distribution, values in make_datasets(rng, n).items():
            expected = sorted(values)
            bucket_count = expected[-1] - expected[0] + 1
            times = {}
            for name in ALGORITHMS:
                if name == "CountingSort" and bucket_count > MAX_COUNTING_BUCKETS:
                    times[name] = None
                else:
                    times[name] = benchmark(name, values, expected, seed)
            results.append(
                {
                    "n": n,
                    "distribution": distribution,
                    "bucket_count": bucket_count,
                    "median_seconds": times,
                }
            )
        print(f"  n={n}: обработаны все пять распределений", flush=True)
    return results


def plot_results(results, out):
    """Графики зависимости от n и сравнение на наибольшем размере."""
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 7.2), layout="constrained")
    for ax, (distribution, title) in zip(axes.flat, DISTRIBUTIONS.items()):
        rows = [row for row in results if row["distribution"] == distribution]
        for name, color in PLOT_COLORS.items():
            times = [row["median_seconds"][name] for row in rows]
            if any(t is not None for t in times):
                ax.loglog(
                    SIZES,
                    [t * 1_000 if t is not None else float("nan") for t in times],
                    "o-",
                    color=color,
                    label=name,
                )
        ax.set(title=title, xlabel="Число элементов", ylabel="Медиана, мс")
        ax.grid(alpha=0.25, which="both")
        if distribution == "random_wide":
            ax.text(
                0.04,
                0.94,
                "CountingSort: диапазон слишком широк",
                transform=ax.transAxes,
                va="top",
                fontsize=8,
            )
    legend_ax = axes.flat[-1]
    legend_ax.axis("off")
    legend_ax.legend(
        *axes.flat[1].get_legend_handles_labels(), loc="center", frameon=False
    )
    fig.savefig(out / "lab04_times.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4.4), layout="constrained")
    rows = [row for row in results if row["n"] == SIZES[-1]]
    for i, (name, color) in enumerate(PLOT_COLORS.items()):
        points = [
            (j, row["median_seconds"][name])
            for j, row in enumerate(rows)
            if row["median_seconds"][name] is not None
        ]
        ax.scatter(
            [j + (i - 2.5) * 0.11 for j, _ in points],
            [t * 1_000 for _, t in points],
            color=color,
            label=name,
            s=42,
        )
    ax.set(yscale="log", ylabel="Медиана, мс", title="Сравнение при n = 100 000")
    ax.set_xticks(
        range(len(rows)),
        [
            "Широкий\nдиапазон",
            "Узкий\nдиапазон",
            "Упорядоченный",
            "Обратный",
            "Почти\nупорядоченный",
        ],
    )
    ax.grid(axis="y", alpha=0.25, which="both")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncols=3, frameon=False)
    fig.savefig(out / "lab04_comparison.png", dpi=150)
    plt.close(fig)


def main():
    """Проверить алгоритмы и при необходимости построить отчётные артефакты."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--out", type=Path, default=Path("lab04/figures"))
    parser.add_argument("--check", action="store_true", help="Только самопроверка")
    args = parser.parse_args()
    seed = load_seed(args.variant)
    print(f"Вариант {args.variant}, seed {seed}", flush=True)
    check_numeric(seed)
    check_stability(seed)
    check_structure()
    print("self_check: OK", flush=True)
    if args.check:
        return

    rows = measure(seed)
    args.out.mkdir(parents=True, exist_ok=True)
    plot_results(rows, args.out)
    payload = {
        "variant": args.variant,
        "seed": seed,
        "repeats": REPEATS,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "max_counting_buckets": MAX_COUNTING_BUCKETS,
        "results": rows,
    }
    (args.out / "results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
