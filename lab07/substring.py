"""Все вхождения непустого шаблона и явные сравнения символов при поиске."""


def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Проверить каждое возможное начало, включая перекрытия."""
    matches = []
    comparisons = 0
    if not pattern:
        return [], 0
    for start in range(len(text) - len(pattern) + 1):
        for offset, char in enumerate(pattern):
            comparisons += 1
            if text[start + offset] != char:
                break
        else:
            matches.append(start)
    return matches, comparisons


def prefix_function(pattern: str) -> list[int]:
    """Длины наибольших собственных префиксов, совпадающих с суффиксами."""
    pi = [0] * len(pattern)
    for i in range(1, len(pattern)):
        length = pi[i - 1]
        while length and pattern[i] != pattern[length]:
            length = pi[length - 1]
        if pattern[i] == pattern[length]:
            length += 1
        pi[i] = length
    return pi


def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Сохранить совпавший префикс при откате и после полного совпадения."""
    if not pattern or len(pattern) > len(text):
        return [], 0
    pi = prefix_function(pattern)
    matches = []
    length = comparisons = 0
    for i, char in enumerate(text):
        while True:
            comparisons += 1
            if char == pattern[length]:
                length += 1
                break
            if length == 0:
                break
            length = pi[length - 1]
        if length == len(pattern):
            matches.append(i + 1 - length)
            length = pi[length - 1]
    return matches, comparisons


def rabin_karp_search(
    text: str, pattern: str, base: int = 256, mod: int = 1_000_000_007
) -> tuple[list[int], int]:
    """Пересчитывать полином окна и проверять каждый кандидат посимвольно."""
    size = len(pattern)
    if not size or size > len(text):
        return [], 0
    factor = 1
    target = window = 0
    for i, char in enumerate(pattern):
        target = (target * base + ord(char)) % mod
        window = (window * base + ord(text[i])) % mod
        if i:
            factor = factor * base % mod

    matches = []
    comparisons = 0
    for start in range(len(text) - size + 1):
        if window == target:
            for offset, char in enumerate(pattern):
                comparisons += 1
                if text[start + offset] != char:
                    break
            else:
                matches.append(start)
        if start + size < len(text):
            rest = window - ord(text[start]) * factor
            window = (rest * base + ord(text[start + size])) % mod
    return matches, comparisons


def bad_char_table(pattern: str) -> dict[str, int]:
    """Самая правая позиция каждого символа."""
    return {char: i for i, char in enumerate(pattern)}


def good_suffix_table(pattern: str) -> list[int]:
    """Сдвиг для совпавшего суффикса pattern[i:], включая весь шаблон."""
    size = len(pattern)
    shifts = [0] * (size + 1)
    borders = [0] * (size + 1)
    i, j = size, size + 1
    borders[i] = j
    # Ищем повтор суффикса с другим предшествующим символом.
    while i:
        while j <= size and pattern[i - 1] != pattern[j - 1]:
            if not shifts[j]:
                shifts[j] = j - i
            j = borders[j]
        i -= 1
        j -= 1
        borders[i] = j

    # Если повтора нет, совместить конец совпадения с префиксом.
    j = borders[0]
    for i in range(size + 1):
        if not shifts[i]:
            shifts[i] = j
        if i == j:
            j = borders[j]
    return shifts


def boyer_moore_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Сравнивать справа налево, выбирая больший из двух безопасных сдвигов."""
    size = len(pattern)
    if not size or size > len(text):
        return [], 0
    last = bad_char_table(pattern)
    shifts = good_suffix_table(pattern)
    matches = []
    start = comparisons = 0
    while start + size <= len(text):
        j = size - 1
        while j >= 0:
            comparisons += 1
            if text[start + j] != pattern[j]:
                break
            j -= 1
        if j < 0:
            matches.append(start)
            start += shifts[0]
        else:
            bad = j - last.get(text[start + j], -1)
            start += max(shifts[j + 1], bad)
    return matches, comparisons
