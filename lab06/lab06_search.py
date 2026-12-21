"""Верификация и измерение трёх алгоритмов поиска для ЛР 6."""

from bisect import bisect_left
import random
from statistics import mean

import matplotlib.pyplot as plt

from lab06.searches import binary_search, interpolation_search, linear_search
from lab_support import median_ms, prepare_lab, require, save_results

SIZES = (1_000, 3_000, 10_000, 30_000, 100_000)
N_KEYS = 200
DISTRIBUTIONS = {"uniform": "Равномерное", "exponential": "Экспоненциальное"}
ALGORITHMS = {
    "Линейный": linear_search,
    "Бинарный": binary_search,
    "Интерполяционный": interpolation_search,
}


def make_dataset(n, distribution, rng):
    """Массивы по параметрам заготовки КИМ-06."""
    if distribution == "uniform":
        return sorted(rng.randint(0, 10 * n) for _ in range(n))
    if distribution == "exponential":
        return sorted(int(rng.expovariate(1 / 1_000)) for _ in range(n))
    raise ValueError(f"Неизвестное распределение: {distribution}")


def pick_keys(values, rng, present):
    """Создать серию запросов с попаданиями или с промахами."""
    if present:
        return [values[rng.randrange(len(values))] for _ in range(N_KEYS)]

    existing = set(values)
    limit = values[-1] + 2
    keys = []
    while len(keys) < N_KEYS:
        key = rng.randint(-limit, limit)
        if key not in existing:
            keys.append(key)
    return keys


def reference_index(values, key):
    """Индекс первого совпадения через bisect или -1."""
    index = bisect_left(values, key)
    return index if index < len(values) and values[index] == key else -1


def check_batch(name, values, keys, expected, results):
    """Сверить найденные индексы с эталоном и проверить счётчики."""
    for key, first, (index, comparisons) in zip(keys, expected, results, strict=True):
        message = f"{name}, ключ {key}, длина {len(values)}, индекс {index}"
        require(comparisons >= 0 and (not values or comparisons > 0), message)
        if name == "Линейный" or first == -1:
            require(index == first, message)
        else:
            require(0 <= index < len(values) and values[index] == key, message)


def self_check(seed):
    """Проверить границы, повторы, счётчики и случайные выборки."""
    cases = [
        ([], [0]),
        ([7], [3, 7, 9]),
        ([-10, -5, 0, 7, 20], [-11, -10, -6, 0, 20, 21]),
        ([4] * 15, [3, 4, 5]),
        ([0, 0, 1, 3, 3, 3, 6], list(range(-1, 8))),
        ([0, 10**80], [0, 1, 10**80]),
    ]
    rng = random.Random(seed)
    for _ in range(250):
        values = sorted(rng.randint(-30, 30) for _ in range(rng.randrange(100)))
        keys = [rng.randint(-40, 40) for _ in range(20)]
        cases.append((values, keys))
    for values, keys in cases:
        expected = [values.index(key) if key in values else -1 for key in keys]
        require(
            expected == [reference_index(values, key) for key in keys],
            "Расхождение эталонов",
        )
        for name, search in ALGORITHMS.items():
            results = [search(values, key) for key in keys]
            check_batch(name, values, keys, expected, results)
    for search in ALGORITHMS.values():
        require(search([], 1) == (-1, 0), "Пустой массив требует ноль сравнений")
    require(linear_search([1, 2, 2], 2) == (1, 2), "Счётчик линейного поиска")
    require(binary_search([1, 2, 3], 3) == (2, 3), "Счётчик бинарного поиска")
    require(interpolation_search([5] * 4, 5) == (0, 2), "Равные края")
    require(interpolation_search([0, 10, 20], 10) == (1, 3), "Счётчик интерполяции")
    # Большой выброс держит зонд на левом крае вплоть до самого ключа.
    skewed = list(range(999)) + [10**9]
    require(
        interpolation_search(skewed, 998)[1] > 3_900,
        "На перекошенных данных число сравнений может быть линейным",
    )


def measure_search(name, search, values, keys):
    """Проверять серию запросов после каждого измерения."""
    expected = [reference_index(values, key) for key in keys]

    def run():
        return [search(values, key) for key in keys]

    def verify(results):
        check_batch(name, values, keys, expected, results)

    comparisons = mean(count for _, count in run())
    micros = median_ms(lambda: run, verify) * 1_000 / len(keys)
    return comparisons, micros


def measure(seed):
    """Замерить все сочетания размера, распределения и типа запроса."""
    rng = random.Random(seed)
    results = []
    for distribution in DISTRIBUTIONS:
        for size in SIZES:
            values = make_dataset(size, distribution, rng)
            for present in (True, False):
                keys = pick_keys(values, rng, present)
                for name, search in ALGORITHMS.items():
                    comparisons, micros = measure_search(name, search, values, keys)
                    results.append(
                        {
                            "distribution": distribution,
                            "n": size,
                            "present": present,
                            "algorithm": name,
                            "comparisons": comparisons,
                            "microseconds_per_query": micros,
                        }
                    )
    return results


def plot_series(axis, results, metric):
    """Показать попадания и промахи каждого алгоритма на одной оси."""
    for color, name in enumerate(ALGORITHMS):
        for present, style in ((True, "-"), (False, "--")):
            points = [
                point
                for point in results
                if point["algorithm"] == name and point["present"] == present
            ]
            axis.loglog(
                [point["n"] for point in points],
                [point[metric] for point in points],
                linestyle=style,
                marker="o",
                color=f"C{color}",
                label=f'{name}, {"есть" if present else "нет"}',
            )


def plot_results(results, out):
    """Сохранить графики сравнений и времени отдельно по распределениям."""
    plt.switch_backend("Agg")
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.7), layout="constrained")
    metrics = {
        "comparisons": "Сравнений на запрос",
        "microseconds_per_query": "Время запроса, мкс",
    }
    for column, (distribution, title) in zip(
        axes.T, DISTRIBUTIONS.items(), strict=True
    ):
        points = [point for point in results if point["distribution"] == distribution]
        for axis, (metric, ylabel) in zip(column, metrics.items(), strict=True):
            plot_series(axis, points, metric)
            axis.set(title=title, xlabel="Размер массива n", ylabel=ylabel)
            axis.grid(alpha=0.25, which="both")
    axes[0, 0].legend(fontsize=8, ncol=2)
    fig.savefig(out / "search.png", dpi=125)
    plt.close(fig)


def main():
    """Запустить самопроверку и при необходимости эксперимент."""
    args, seed = prepare_lab(__doc__, "lab06", self_check)
    if not args.check:
        results = measure(seed)
        save_results(args.out, seed, queries_per_series=N_KEYS, measurements=results)
        plot_results(results, args.out)
        print(f"Измерено сочетаний: {len(results)}. Результаты: {args.out}")


if __name__ == "__main__":
    main()
