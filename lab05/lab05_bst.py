"""ЛР 5. Проверка BST и сравнение времени поиска с линейным поиском."""

from __future__ import annotations

import argparse
import json
import random
from collections.abc import Callable, Iterable
from pathlib import Path
from statistics import median
from time import perf_counter

from lab05.bst import BST

SIZES = (1_000, 3_000, 10_000, 30_000, 100_000)
QUERIES = 1_000
REPEATS = 5


def expect(condition: bool, message: str) -> None:
    """Проверка, которая работает и при python -O."""
    if not condition:
        raise ValueError(message)


def build(keys: Iterable[int]) -> BST:
    """Построить дерево последовательной вставкой ключей."""
    tree = BST()
    for key in keys:
        tree.insert(key)
    return tree


def check_traversals() -> None:
    """Сверить точные порядки обходов, размер и высоту."""
    empty = BST()
    empty.delete(0)
    expect(not empty.search(0), "Поиск в пустом дереве")
    expect(empty.height() == -1 and empty.size() == 0, "Пустое дерево")
    traversals = (
        (BST.in_order, [1, 3, 4, 6, 7, 8, 10, 13, 14]),
        (BST.pre_order, [8, 3, 1, 6, 4, 7, 10, 14, 13]),
        (BST.post_order, [1, 4, 7, 6, 3, 13, 14, 10, 8]),
        (BST.level_order, [8, 3, 10, 1, 6, 14, 4, 7, 13]),
    )
    tree = build([8, 3, 10, 1, 6, 14, 4, 7, 13, 8, 13])
    for traverse, expected in traversals:
        expect(traverse(empty) == [], f"Пустое дерево: {traverse.__name__}")
        expect(traverse(tree) == expected, f"Неверный {traverse.__name__}")
    expect(tree.height() == 3 and tree.size() == 9, "Высота или размер дерева")
    chain = build(range(1_100))
    expect(chain.height() == 1_099 and chain.size() == 1_100, "Высота цепочки")
    expect(chain.search(1_099), "Поиск в конце цепочки")
    chain.delete(1_099)
    expect(not chain.search(1_099) and chain.size() == 1_099, "Удаление в цепочке")


def check_deletion() -> None:
    """Удалить корень, лист и узлы с детьми, включая преемника с ребёнком."""
    tree = build([50, 30, 70, 60, 80, 65])
    steps = [
        (50, [60, 30, 70, 65, 80]),
        (70, [60, 30, 80, 65]),
        (80, [60, 30, 65]),
        (30, [60, 65]),
        (30, [60, 65]),
        (60, [65]),
        (65, []),
    ]
    for key, expected in steps:
        tree.delete(key)
        expect(tree.pre_order() == expected, f"Форма дерева после delete({key})")
        expect(tree.in_order() == sorted(expected), "Порядок после удаления")
        expect(not tree.search(key), f"Ключ {key} остался в дереве")
        expect(tree.size() == len(expected), "Размер после удаления")


def check_against_set(seed: int) -> None:
    """После каждой случайной команды сверить ключи и размер с эталоном."""
    rng = random.Random(seed)
    for run in range(100):
        tree = BST()
        reference: set[int] = set()
        for step in range(80):
            key = rng.randint(-30, 30)
            operation = rng.choice(("insert", "delete", "search"))
            context = f"прогон {run + 1}, шаг {step + 1}, {operation}({key})"
            if operation == "insert":
                tree.insert(key)
                reference.add(key)
            elif operation == "delete":
                tree.delete(key)
                reference.discard(key)
            else:
                expect(tree.search(key) == (key in reference), context)
            expect(tree.in_order() == sorted(reference), f"Ключи: {context}")
            expect(tree.size() == len(reference), f"Размер: {context}")
        for key in range(-31, 32):
            expect(tree.search(key) == (key in reference), f"Поиск {key}, {run + 1}")


def measure(lookup: Callable[[int], bool], queries: list[int]) -> float:
    """Медиана времени пакета запросов в миллисекундах после прогрева."""

    def batch() -> None:
        for query in queries:
            lookup(query)

    batch()
    times = []
    for _ in range(REPEATS):
        started = perf_counter()
        batch()
        times.append((perf_counter() - started) * 1_000)
    return median(times)


def run_benchmarks(seed: int) -> None:
    """Построить BST заранее и измерить поиск на одинаковых запросах."""
    rng = random.Random(seed)
    print(f"{'n':>8} {'h':>4} {'попадания':>10} {'BST, мс':>12} {'список, мс':>12}")
    for count in SIZES:
        keys = rng.sample(range(10 * count), count)
        queries = [rng.randrange(10 * count) for _ in range(QUERIES)]
        tree = build(keys)
        expected = set(keys)
        expect(
            tree.in_order() == sorted(expected) and tree.size() == count,
            f"Инвариант на данных варианта, n={count}",
        )
        expect(
            all(tree.search(key) == (key in expected) for key in queries),
            f"Поиск на данных варианта, n={count}",
        )
        height = tree.height()
        hits = sum(query in expected for query in queries)

        def search_list(query: int, array: list[int] = keys) -> bool:
            return query in array

        bst_ms = measure(tree.search, queries)
        list_ms = measure(search_list, queries)
        print(f"{count:>8} {height:>4} {hits:>10} {bst_ms:>12.3f} {list_ms:>12.3f}")


def main() -> None:
    """Сверить вариант, запустить самопроверку и при необходимости замеры."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, required=True)
    parser.add_argument("--check", action="store_true", help="Только самопроверка")
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / "data/generated/manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    seed = 30 + args.variant
    if (args.variant, seed) != (manifest["variant"], manifest["seed"]):
        parser.error(
            f"Ожидался вариант {manifest['variant']} (seed {manifest['seed']})"
        )

    check_traversals()
    check_deletion()
    check_against_set(seed)
    print(f"Вариант {args.variant}, seed {seed}")
    print("self_check: OK (4 обхода, высота, удаление, 8 000 случайных команд)")
    if not args.check:
        run_benchmarks(seed)


if __name__ == "__main__":
    main()
