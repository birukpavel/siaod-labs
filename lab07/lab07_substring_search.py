"""Сверка и сравнение четырёх алгоритмов поиска подстрок для ЛР 7."""

from itertools import product
import random

import matplotlib.pyplot as plt

from lab07.substring_search import (
    boyer_moore_search,
    kmp_search,
    naive_search,
    prefix_function,
    rabin_karp_search,
)
from lab_support import median_ms, prepare_lab, require, save_results

TEXT_SIZE = 1_000_000
N_PATTERNS = 10
SMALL_ALPHABET = "abcdefg"
SYLLABLES = tuple(c + v for c in "bdklmnprstv" for v in "aeiou")
TEXT_NAMES = {"natural": "Псевдослова", "small": "Малый алфавит"}
ALGORITHMS = {
    "Наивный": naive_search,
    "КМП": kmp_search,
    "Рабин–Карп": rabin_karp_search,
    "Бойер–Мур": boyer_moore_search,
}


def reference_occurrences(text, pattern):
    """Получить все позиции через str.find со сдвигом на один символ."""
    positions = []
    if not pattern:
        return positions
    start = text.find(pattern)
    while start != -1:
        positions.append(start)
        start = text.find(pattern, start + 1)
    return positions


def self_check(seed):
    """Проверить перекрытия, границы, Юникод, коллизии и счётчики."""
    require(prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0], "π(abcabcd)")
    require(prefix_function("aabaaab") == [0, 1, 0, 1, 2, 2, 3], "π(aabaaab)")
    require(rabin_karp_search("caa", "a", mod=2) == ([1, 2], 3), "Коллизия хеша")
    require(naive_search("ababa", "aba") == ([0, 2], 7), "Счётчик наивного")
    require(kmp_search("ababa", "aba") == ([0, 2], 5), "Счётчик КМП")
    require(rabin_karp_search("ababa", "aba") == ([0, 2], 6), "Счётчик Рабина–Карпа")
    require(boyer_moore_search("ababa", "aba") == ([0, 2], 6), "Счётчик Бойера–Мура")

    cases = [
        ("aaaa", "aa", [0, 1, 2]),
        ("abc", "abc", [0]),
        ("abc", "abcd", []),
        ("", "a", []),
        ("abc", "", []),
        ("ёж🍏ёж🍏ёж", "ёж🍏ёж", [0, 3]),
        ("zzzzz", "abc", []),
    ]
    for text, pattern, expected in cases:
        require(reference_occurrences(text, pattern) == expected, "Ошибка эталона")
        check_searches(text, pattern, expected)

    patterns = [
        "".join(chars) for width in range(6) for chars in product("ab", repeat=width)
    ]
    for size in range(9):
        for chars in product("ab", repeat=size):
            text = "".join(chars)
            for pattern in patterns:
                check_searches(text, pattern, reference_occurrences(text, pattern))

    rng = random.Random(seed)
    for _ in range(500):
        text = "".join(rng.choices("abё🍏", k=rng.randrange(150)))
        pattern = "".join(rng.choices("abё🍏", k=rng.randrange(15)))
        check_searches(text, pattern, reference_occurrences(text, pattern))


def check_searches(text, pattern, expected):
    """Сверить каждый алгоритм с библиотечным и наивным эталоном."""
    for name, search in ALGORITHMS.items():
        positions, comparisons = search(text, pattern)
        require(
            positions == expected and comparisons >= 0, f"{name}: {text!r}, {pattern!r}"
        )
        if not 0 < len(pattern) <= len(text):
            require(comparisons == 0, f"{name}: сравнений быть не должно")


def make_cases(seed):
    """Воспроизвести набор texts из генератора курса без записи временных файлов."""
    rng = random.Random(seed)
    small = "".join(rng.choices(SMALL_ALPHABET, k=TEXT_SIZE))
    words = []
    length = 0
    while length < TEXT_SIZE:
        word = "".join(rng.choice(SYLLABLES) for _ in range(rng.randint(2, 5)))
        words.append(word)
        length += len(word) + 1

    texts = {"natural": " ".join(words), "small": small}
    for number in range(N_PATTERNS):
        name = "natural" if number % 2 == 0 else "small"
        text = texts[name]
        while True:
            width = rng.randint(3, 30)
            start = rng.randrange(len(text) - width + 1)
            pattern = text[start : start + width]
            if pattern == pattern.strip():
                yield number + 1, name, text, pattern
                break


def measure_search(search, text, pattern, expected):
    """Измерить поиск, проверяя результат вне таймера."""

    def run():
        return search(text, pattern)

    def verify(result):
        require(result[0] == expected, f"{search.__name__}: несовпадение с эталоном")

    result = run()
    verify(result)
    return result[1], median_ms(lambda: run, verify)


def measure(seed):
    """Измерить оба типа текста на всех шаблонах варианта."""
    results = []
    for number, name, text, pattern in make_cases(seed):
        expected = reference_occurrences(text, pattern)
        require(bool(expected), "Шаблон курса должен встречаться в тексте")
        for label, search in ALGORITHMS.items():
            comparisons, millis = measure_search(search, text, pattern, expected)
            results.append(
                {
                    "pattern_id": number,
                    "text": name,
                    "text_length": len(text),
                    "pattern": pattern,
                    "length": len(pattern),
                    "matches": len(expected),
                    "algorithm": label,
                    "comparisons": comparisons,
                    "milliseconds": millis,
                }
            )
    return results


def plot_patterns(axis, groups, metric):
    """Показать сравнение алгоритмов для одного типа текста."""
    first = next(iter(groups.values()))
    ticks = [f'{point["length"]} / №{point["pattern_id"]}' for point in first]
    axis.set_xticks(range(len(ticks)), ticks)
    for name, points in groups.items():
        axis.semilogy(
            range(len(ticks)), [point[metric] for point in points], "-o", label=name
        )


def plot_results(results, out):
    """Показать время и сравнения для каждого шаблона обоих текстов."""
    plt.switch_backend("Agg")
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.7), layout="constrained")
    metrics = {"comparisons": "Сравнения символов", "milliseconds": "Время поиска, мс"}
    for column, (text_name, title) in zip(axes.T, TEXT_NAMES.items(), strict=True):

        groups = {
            name: sorted(
                (
                    point
                    for point in results
                    if point["text"] == text_name and point["algorithm"] == name
                ),
                key=lambda point: (point["length"], point["pattern_id"]),
            )
            for name in ALGORITHMS
        }
        for axis, (metric, ylabel) in zip(column, metrics.items(), strict=True):
            plot_patterns(axis, groups, metric)
            axis.set(title=title, xlabel="Длина / № шаблона", ylabel=ylabel)
            axis.grid(alpha=0.25, which="both")
    axes[0, 0].legend(fontsize=8, ncol=2)
    fig.savefig(out / "substring_search.png", dpi=125)
    plt.close(fig)


def main():
    """Запустить самопроверку и при необходимости эксперимент."""
    args, seed = prepare_lab(__doc__, "lab07", self_check)
    if not args.check:
        results = measure(seed)
        save_results(args.out, seed, measurements=results)
        plot_results(results, args.out)
        print(f"Измерено сочетаний: {len(results)}. Результаты: {args.out}")


if __name__ == "__main__":
    main()
