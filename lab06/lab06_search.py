"""ЛР 6. Проверка поиска и сравнение двух распределений."""

from bisect import bisect_left
from pathlib import Path
from random import Random

import matplotlib.pyplot as plt

from experiments import expect, measure, options, save
from lab06.search import binary_search, interpolation_search, linear_search

ALGORITHMS = {
    "Линейный": linear_search,
    "Бинарный": binary_search,
    "Интерполяционный": interpolation_search,
}
SIZES = (1000, 3000, 10000, 30000, 100000)
DISTRIBUTIONS = ("Равномерное", "Экспоненциальное")
FOLDER = Path("lab06")


def verify(values, key, search):
    """При повторах допустим любой индекс с нужным значением."""
    pos, count = search(values, key)
    ref = bisect_left(values, key)
    present = ref < len(values) and values[ref] == key
    found = 0 <= pos < len(values) and values[pos] == key
    expect(found if present else pos == -1, f"{search.__name__}, ключ {key}")
    expect(count > 0 if values else count == 0, "Счётчик сравнений")


def self_check(seed):
    """Границы, дубли, случайные запросы и проверяемые вручную счётчики."""
    rng = Random(seed)
    for values in ([], [7], [7] * 5, [-5, 0, 3, 3, 9], [0, 1, 2, 10**50]):
        for key in [-6, 0, 4, 7, 10, *values]:
            for search in ALGORITHMS.values():
                verify(values, key, search)
    for _ in range(1000):
        values = sorted(rng.randint(-20, 20) for _ in range(rng.randrange(60)))
        key = rng.randint(-25, 25)
        for search in ALGORITHMS.values():
            verify(values, key, search)
    expect(linear_search([1, 2], 2) == (1, 2), "Линейный")
    expect(binary_search([1, 2, 3], 3) == (2, 3), "Бинарный")
    expect(interpolation_search([5, 5], 5) == (0, 3), "Равные края")
    skew = [*range(1000), 10**12]
    expect(interpolation_search(skew, 999) == (999, 4999), "Деградация")


def dataset(rng, size, distribution):
    """Распределения и запросы из заготовки КИМ-06."""
    if distribution == DISTRIBUTIONS[0]:
        values = sorted(rng.randint(0, 10 * size) for _ in range(size))
    else:
        values = sorted(int(rng.expovariate(0.001)) for _ in range(size))
    hits = rng.choices(values, k=200)
    have = set(values)
    limit = values[-1] + 2
    misses = []
    while len(misses) < 200:
        key = rng.randint(-limit, limit)
        if key not in have:
            misses.append(key)
    return values, {"Есть": hits, "Нет": misses}


def benchmark(search, values, keys):
    """Эталон и подсчёт среднего вынесены за границы замера."""
    for key in keys:
        verify(values, key, search)
    count = sum(search(values, key)[1] for key in keys) / len(keys)

    def series():
        for key in keys:
            search(values, key)

    return count, round(measure(series, len(keys)), 5)


def plot(rows, column, label, name):
    """Разделить успешные и неуспешные запросы на каждом распределении."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), layout="constrained")
    for row, dist in zip(axes, DISTRIBUTIONS):
        for axis, state in zip(row, ("Есть", "Нет")):
            for algorithm in ALGORITHMS:
                points = [r[column] for r in rows if r[:3] == (dist, state, algorithm)]
                axis.loglog(SIZES, points, "o-", label=algorithm)
            axis.set(title=f"{dist} · ключ: {state.lower()}", xlabel="n", ylabel=label)
            axis.grid(alpha=0.25)
    axes[0, 0].legend()
    fig.savefig(FOLDER / name, dpi=145)
    plt.close(fig)


def main():
    """Запустить проверку и измерения варианта."""
    seed, check_only = options()
    self_check(seed)
    print("self_check: OK")
    if check_only:
        return
    rng = Random(seed)
    rows = []
    for dist in DISTRIBUTIONS:
        for size in SIZES:
            values, queries = dataset(rng, size, dist)
            for state, keys in queries.items():
                for name, search in ALGORITHMS.items():
                    rows.append(
                        (dist, state, name, size, *benchmark(search, values, keys))
                    )
    save(FOLDER, [("Распределение", "Ключ", "Поиск", "n", "Сравнения", "мкс"), *rows])
    plot(rows, 4, "Сравнения на запрос", "comparisons.png")
    plot(rows, 5, "мкс на запрос", "time.png")


if __name__ == "__main__":
    main()
