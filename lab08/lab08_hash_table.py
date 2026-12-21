"""Верификация и измерение цепочечной хеш-таблицы для ЛР 8."""

from collections import Counter
import random
from string import ascii_lowercase

import matplotlib.pyplot as plt

from lab08.hash_table import HashTable, bad_hash, poly_hash
from lab_support import median_ms, prepare_lab, require, save_results

ALPHAS = (0.1, 0.25, 0.5, 0.75, 1.0, 2.0)
CAPACITY = 4_096
N_PROBES = 1_000
N_INSERTS = 128
HASH_FUNCTIONS = {"Полиномиальный": poly_hash, "Первый символ": bad_hash}


def check_invariants(table):
    """Проверить адресацию всех ключей, отсутствие дублей и размер."""
    buckets = table._buckets  # pylint: disable=protected-access
    hash_fn = table._hash_fn  # pylint: disable=protected-access
    seen = set()
    for index, bucket in enumerate(buckets):
        for key, _ in bucket:
            require(hash_fn(key, len(buckets)) == index, "Ключ в чужом бакете")
            require(key not in seen, "Дубликат ключа")
            seen.add(key)
    require(len(seen) == sum(map(len, buckets)) == len(table), "Ошибочный размер")


def random_keys(rng, count):
    """Сгенерировать различные строки в воспроизводимом порядке."""
    keys = {}
    while len(keys) < count:
        key = "".join(rng.choice(ascii_lowercase) for _ in range(8))
        keys[key] = None
    return list(keys)


def check_delete_missing(table, key):
    """Ожидать KeyError при попытке удалить отсутствующий ключ."""
    try:
        table.delete(key)
    except KeyError:
        return
    raise AssertionError(f"Отсутствующий ключ удалён: {key!r}")


def check_threshold():
    """Проверить границу 0,75 и сохранение ключей после расширения."""
    table = HashTable(hash_fn=bad_hash)
    keys = ("", "ёж", "🍏", "aa", "ab", "ac", "ad")
    require(table.get("нет", -1) == -1 and len(table) == 0, "Пустая таблица")
    check_delete_missing(table, "нет")
    require(poly_hash("abc", 97) == (97 * 31**2 + 98 * 31 + 99) % 97, "Хеш Горнера")
    for value, key in enumerate(keys[:6]):
        table.put(key, value)
    require(len(table.chain_lengths()) == 8 and table.load_factor == 0.75, "Порог")
    table.put("ab", None)
    require(len(table) == 6 and table.get("ab", -1) is None, "Обновление на пороге")
    table.put("ad", 6)
    require(len(table.chain_lengths()) == 16 and len(table) == 7, "Расширение")
    require([table.get(key) for key in keys] == [0, 1, 2, 3, None, 5, 6], "Потеря пары")
    table.delete("ab")
    require(table.get("ab", -1) == -1 and table.get("ac") == 5, "Удаление в цепочке")
    check_delete_missing(table, "ab")
    check_invariants(table)


def check_against_dict(seed, hash_fn):
    """Сверить таблицу со словарём на 2 000 случайных команд."""
    rng = random.Random(seed)
    table, reference = HashTable(hash_fn=hash_fn), {}
    keys = random_keys(rng, 70)
    for _ in range(2_000):
        key = rng.choice(keys)
        operation = rng.random()
        if operation < 0.5:
            value = rng.randrange(1_000)
            table.put(key, value)
            reference[key] = value
        elif operation < 0.8:
            require(table.get(key, -1) == reference.get(key, -1), "Расхождение get")
        elif key in reference:
            table.delete(key)
            del reference[key]
        else:
            check_delete_missing(table, key)
        require(len(table) == len(reference), "Расхождение размеров")
        require(table.load_factor <= 0.75, "Превышен порог загрузки")
        require(
            all(table.get(probe, -1) == reference.get(probe, -1) for probe in keys),
            "Расхождение содержимого",
        )
        check_invariants(table)


def chain_experiment(seed):
    """Сравнить длины цепочек для обеих функций при одинаковой загрузке."""
    keys = random_keys(random.Random(seed), 2_000)
    results = {}
    for name, hash_fn in HASH_FUNCTIONS.items():
        table = HashTable(512, hash_fn, max_load_factor=float("inf"))
        for index, key in enumerate(keys):
            table.put(key, index)
        check_invariants(table)
        results[name] = dict(sorted(Counter(table.chain_lengths()).items()))
    return results


def table_factory(hash_fn, items):
    """Подготовить хеш-таблицу с фиксированной ёмкостью до запуска таймера."""
    table = HashTable(CAPACITY, hash_fn, max_load_factor=float("inf"))
    for key, value in items:
        table.put(key, value)
    return table, table.put


def dict_factory(items):
    """Подготовить dict с теми же парами до запуска таймера."""
    data = dict(items)
    return data, data.__setitem__


def measure_operations(factory, items, queries, new_items):
    """Замерить get и вставку новых ключей на отдельно заполненных таблицах."""
    table, _ = factory(items)
    reference = dict(items)
    expected = [reference.get(key, -1) for key in queries]

    def read_batch():
        return [table.get(key, -1) for key in queries]

    def verify_reads(results):
        require(results == expected, "Ошибка при замере get")

    def prepare_insert():
        # Перед каждым повтором исходная загрузка восстанавливается.
        data, put = factory(items)

        def insert_batch():
            for key, value in new_items:
                put(key, value)
            return data

        return insert_batch

    def verify_inserts(data):
        require(len(data) == len(items) + len(new_items), "Ошибка размера после put")
        require(
            all(data.get(key, -1) == value for key, value in new_items),
            "Ошибка при замере put",
        )

    return {
        "get": median_ms(lambda: read_batch, verify_reads) * 1_000 / len(queries),
        "put": median_ms(prepare_insert, verify_inserts) * 1_000 / len(new_items),
    }


def measure(seed):
    """Провести эксперименты при шести уровнях начальной загрузки."""
    rng = random.Random(seed)
    factories = {
        "Полиномиальный": lambda items: table_factory(poly_hash, items),
        "Первый символ": lambda items: table_factory(bad_hash, items),
        "dict": dict_factory,
    }
    results = []
    for alpha in ALPHAS:
        size = int(CAPACITY * alpha)
        keys = random_keys(rng, size + N_INSERTS + N_PROBES // 2)
        items = list(zip(keys[:size], range(size), strict=True))
        new_items = list(
            zip(
                keys[size : size + N_INSERTS],
                range(size, size + N_INSERTS),
                strict=True,
            )
        )
        queries = rng.choices(keys[:size], k=N_PROBES // 2)
        queries.extend(keys[size + N_INSERTS :])
        rng.shuffle(queries)
        for name, factory in factories.items():
            timings = measure_operations(factory, items, queries, new_items)
            results.append(
                {
                    "initial_alpha": size / CAPACITY,
                    "initial_size": size,
                    "backend": name,
                    "microseconds_per_operation": timings,
                }
            )
    return results


def plot_results(results, histograms, out):
    """Построить гистограммы и зависимость времени операций от загрузки."""
    plt.switch_backend("Agg")
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.7), layout="constrained")
    for axis, (name, counts) in zip(axes[0], histograms.items(), strict=True):
        ticks = list(range(len(counts)))
        axis.bar(ticks, list(counts.values()))
        axis.set_xticks(ticks, list(counts), rotation=45, fontsize=8)
        axis.set(title=name, xlabel="Длина цепочки", ylabel="Количество бакетов")
        axis.grid(axis="y", alpha=0.25)
    for axis, operation in zip(axes[1], ("get", "put"), strict=True):
        for name in (*HASH_FUNCTIONS, "dict"):
            points = [point for point in results if point["backend"] == name]
            axis.semilogy(
                [point["initial_alpha"] for point in points],
                [point["microseconds_per_operation"][operation] for point in points],
                "-o",
                label=name,
            )
        axis.set(title=operation, xlabel="Начальная загрузка α", ylabel="мкс/операция")
        axis.grid(alpha=0.25, which="both")
        axis.legend(fontsize=8)
    fig.savefig(out / "hash_table.png", dpi=125)
    plt.close(fig)


def self_check(seed):
    """Проверить порог и обе хеш-функции."""
    check_threshold()
    for hash_fn in HASH_FUNCTIONS.values():
        check_against_dict(seed, hash_fn)


def main():
    """Запустить самопроверку и при необходимости эксперимент."""
    args, seed = prepare_lab(__doc__, "lab08", self_check)
    if not args.check:
        histograms = chain_experiment(seed)
        results = measure(seed)
        save_results(args.out, seed, histograms=histograms, measurements=results)
        plot_results(results, histograms, args.out)
        print(f"Измерено сочетаний: {len(results)}. Результаты: {args.out}")


if __name__ == "__main__":
    main()
