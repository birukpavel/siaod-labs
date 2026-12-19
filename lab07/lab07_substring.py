"""ЛР 7. Сверка и замеры поиска подстрок на текстах варианта."""

from itertools import product
from pathlib import Path
from random import Random

import matplotlib.pyplot as plt

from experiments import DATA, expect, measure, options, save
from lab07.substring import (
    boyer_moore_search,
    kmp_search,
    naive_search,
    prefix_function,
    rabin_karp_search,
)

SEARCHES = {
    "Наивный": naive_search,
    "КМП": kmp_search,
    "Рабин–Карп": rabin_karp_search,
    "Бойер–Мур": boyer_moore_search,
}
TEXTS = {"Малый": "texts_small_alphabet.txt", "Слоги": "texts_natural.txt"}
LENGTHS = (4, 16, 64)
FOLDER = Path("lab07")


def reference_occurrences(text, pattern):
    """Эталон с разрешёнными перекрытиями."""
    positions = []
    if pattern:
        start = text.find(pattern)
        while start >= 0:
            positions.append(start)
            start = text.find(pattern, start + 1)
    return positions


def verify(text, pattern):
    """Сравнить упорядоченные списки и проверить счётчики."""
    expected = reference_occurrences(text, pattern)
    for name, search in SEARCHES.items():
        positions, comparisons = search(text, pattern)
        expect(positions == expected, f"{name}, шаблон {pattern!r}")
        if not pattern or len(pattern) > len(text):
            expect(comparisons == 0, "Лишние сравнения")
        elif search is kmp_search:
            expect(len(text) <= comparisons <= 2 * len(text), "Счётчик КМП")
        else:
            expect(
                comparisons >= len(expected) * len(pattern), f"Мало сравнений: {name}"
            )
    return len(expected)


def self_check(seed):
    """Перебор коротких слов, коллизии и проверка полных файлов."""
    expect(prefix_function("ababaca") == [0, 0, 1, 2, 3, 0, 1], "Префикс")
    expect(rabin_karp_search("abc", "bc", mod=1) == ([1], 3), "Коллизия")
    for search in SEARCHES.values():
        expect(search("x", "x") == ([0], 1), "Одно сравнение")
    for size in range(8):
        for word in product("ab", repeat=size):
            for length in range(5):
                for pattern in product("ab", repeat=length):
                    verify("".join(word), "".join(pattern))
    rng = Random(seed)
    for _ in range(500):
        text = "".join(rng.choices("яё🙂", k=80))
        start = rng.randrange(60)
        verify(text, text[start : start + rng.randint(1, 20)])
    texts = {
        name: (DATA / name).read_text(encoding="utf-8").rstrip("\n")
        for name in TEXTS.values()
    }
    cases = (DATA / "patterns.txt").read_text(encoding="utf-8").splitlines()
    for case in cases:
        name, pattern = case.split("\t")
        expect(verify(texts[name], pattern) > 0, "Ожидалось вхождение")
    print(f"self_check: OK, шаблонов генератора: {len(cases)}")
    return texts


def plot(rows):
    """Отдельные масштабы для сравнений и времени."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), layout="constrained")
    for row, kind in zip(axes, TEXTS):
        for axis, column, label in zip(row, (4, 5), ("Сравнения", "мс")):
            for name in SEARCHES:
                points = [r[column] for r in rows if r[:2] == (kind, name)]
                axis.plot([str(n) for n in LENGTHS], points, "o-", label=name)
            if column == 4:
                axis.set_yscale("log")
            axis.set(title=kind, xlabel="Длина шаблона", ylabel=label)
            axis.grid(alpha=0.25)
    axes[0, 0].legend()
    fig.savefig(FOLDER / "search.png", dpi=145)
    plt.close(fig)


def benchmark(text, pattern, search):
    """В замер входит подготовка шаблона и построение ответа."""
    matches, comparisons = search(text, pattern)
    elapsed = measure(lambda: search(text, pattern))
    return len(matches), comparisons, round(elapsed / 1000, 4)


def main():
    """Выбрать вложенные шаблоны с гарантированным совпадением."""
    seed, check_only = options()
    texts = self_check(seed)
    if check_only:
        return
    rng = Random(seed)
    rows = []
    for kind, filename in TEXTS.items():
        text = texts[filename][:100_000]
        start = rng.randrange(len(text) - LENGTHS[-1] + 1)
        print(kind, len(set(text)), start)
        for length in LENGTHS:
            pattern = text[start : start + length]
            expect(verify(text, pattern) > 0, "Шаблон потерян")
            for name, search in SEARCHES.items():
                rows.append((kind, name, length, *benchmark(text, pattern, search)))
    save(FOLDER, [("Текст", "Метод", "Длина", "Найдено", "Сравнения", "мс"), *rows])
    plot(rows)


if __name__ == "__main__":
    main()
