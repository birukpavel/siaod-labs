"""ЛР 8. Распределение ключей по корзинам и стоимость операций."""

from collections import Counter
from pathlib import Path
from random import Random

import matplotlib.pyplot as plt

from experiments import DATA, expect, measure, options, save
from lab08.checks import self_check
from lab08.hash_table import HashTable, bad_hash, poly_hash

FOLDER = Path("lab08")
CAPACITY = 4096
LOADS = (0.1, 0.25, 0.5, 0.75, 1.0, 2.0)


def histograms(keys):
    """Сравнить две функции на одних и тех же 2000 различных ключах."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for axis, function in zip(axes, (poly_hash, bad_hash)):
        table = HashTable(512, function, float("inf"))
        for key in keys:
            table.put(key, 1)
        table.check_invariants()
        lengths = table.chain_lengths()
        counts = Counter(lengths)
        print(function.__name__, sorted(counts.items()))
        bars = axis.bar(
            [str(k) for k in sorted(counts)], [counts[k] for k in sorted(counts)]
        )
        axis.bar_label(bars)
        axis.set(title=function.__name__, xlabel="Длина цепочки", ylabel="Число корзин")
        axis.margins(y=0.15)
    fig.savefig(FOLDER / "chains.png", dpi=150)
    plt.close(fig)


def prepared(keys):
    """Подготовить одну пару контейнеров без автоматического изменения α."""
    table = HashTable(CAPACITY, max_load_factor=float("inf"))
    for key in keys:
        table.put(key, 1)
    return table, dict.fromkeys(keys, 1)


def lookup_times(keys, rng):
    """Одни и те же успешные запросы к заполненным контейнерам."""
    table, reference = prepared(keys)
    probes = rng.choices(keys, k=1000)

    def series(container):
        for key in probes:
            container.get(key)

    return (
        measure(lambda: series(table), len(probes)),
        measure(lambda: series(reference), len(probes)),
    )


def insertion_times(keys, additions):
    """Каждая серия получает заново заполненную таблицу до старта таймера."""
    pairs = [prepared(keys) for _ in range(6)]
    tables = iter(pair[0] for pair in pairs)
    references = iter(pair[1] for pair in pairs)

    def insert_table():
        table = next(tables)
        for key in additions:
            table.put(key, 2)

    def insert_dict():
        reference = next(references)
        for key in additions:
            reference[key] = 2

    times = measure(insert_table, len(additions)), measure(insert_dict, len(additions))
    for table, reference in pairs:
        table.check_invariants()
        expect(len(table) == len(reference) == len(keys) + len(additions), "Размер")
    return times


def plot(rows):
    """Сопоставить затраты на одну операцию при разных загрузках."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for axis, column, title in zip(
        axes, (1, 3), ("get · попадание", "put · новый ключ")
    ):
        for index, name in enumerate(("HashTable", "dict")):
            axis.plot(
                [r[0] for r in rows],
                [row[column + index] for row in rows],
                "o-",
                label=name,
            )
        axis.set(
            title=title, xlabel="Загрузка таблицы до серии, α", ylabel="мкс на операцию"
        )
        axis.set_xticks(LOADS, rotation=35, ha="right", labels=[str(x) for x in LOADS])
        axis.grid(alpha=0.3)
        axis.legend()
    fig.savefig(FOLDER / "time.png", dpi=150)
    plt.close(fig)


def main():
    """Проверить поток ключей варианта и выполнить эксперименты."""
    seed, check_only = options()
    keys = (DATA / "pairs_keys.txt").read_text(encoding="utf-8").splitlines()
    self_check(keys, seed)
    if check_only:
        return
    unique = list(dict.fromkeys(keys))
    rng = Random(seed)
    rng.shuffle(unique)
    expect(len(unique) >= 2 * CAPACITY + 100, "Недостаточно ключей")
    histograms(unique[:2000])
    rows = []
    for load in LOADS:
        size = int(CAPACITY * load)
        initial = unique[:size]
        get = lookup_times(initial, rng)
        put = insertion_times(initial, unique[size : size + 100])
        rows.append((size / CAPACITY, *get, *put))
    save(
        FOLDER,
        [("α", "get мкс", "dict.get мкс", "put мкс", "dict присваивание мкс"), *rows],
    )
    plot(rows)


if __name__ == "__main__":
    main()
