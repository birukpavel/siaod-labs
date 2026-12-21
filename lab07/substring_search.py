"""Поиск всех вхождений подстроки, включая перекрывающиеся."""

SearchResult = tuple[list[int], int]


def match_at(text, pattern, start):
    """Проверить окно слева направо и посчитать сравнения символов."""
    for offset, char in enumerate(pattern):
        if text[start + offset] != char:
            return False, offset + 1
    return True, len(pattern)


def naive_search(text: str, pattern: str) -> SearchResult:
    """Сдвигать окно на один символ после каждой проверки."""
    if not pattern:
        return [], 0
    positions = []
    comparisons = 0
    for start in range(len(text) - len(pattern) + 1):
        matched, count = match_at(text, pattern, start)
        comparisons += count
        if matched:
            positions.append(start)
    return positions, comparisons


def prefix_function(pattern: str) -> list[int]:
    """Для каждого префикса найти длину его наибольшей границы."""
    prefix = [0] * len(pattern)
    for index in range(1, len(pattern)):
        length = prefix[index - 1]
        while length and pattern[index] != pattern[length]:
            length = prefix[length - 1]
        if pattern[index] == pattern[length]:
            length += 1
        prefix[index] = length
    return prefix


def kmp_search(text: str, pattern: str) -> SearchResult:
    """После совпадения или ошибки продолжить с подходящей границы шаблона."""
    width = len(pattern)
    if not 0 < width <= len(text):
        return [], 0
    prefix = prefix_function(pattern)
    positions = []
    matched = comparisons = 0
    for index, char in enumerate(text):
        while True:
            comparisons += 1
            if char == pattern[matched]:
                matched += 1
                break
            if matched == 0:
                break
            matched = prefix[matched - 1]
        if matched == width:
            positions.append(index - width + 1)
            matched = prefix[matched - 1]
    return positions, comparisons


def polynomial_hash(value: str, base: int, mod: int) -> int:
    """Посчитать полиномиальный хеш по схеме Горнера."""
    result = 0
    for char in value:
        result = (result * base + ord(char)) % mod
    return result


def rabin_karp_search(
    text: str, pattern: str, base: int = 256, mod: int = 1_000_000_007
) -> SearchResult:
    """Обновлять полиномиальный хеш окна и сверять символы при совпадении."""
    width = len(pattern)
    if not 0 < width <= len(text):
        return [], 0
    if mod <= 0 or base <= 0:
        raise ValueError("Основание и модуль должны быть положительными")
    target_hash = polynomial_hash(pattern, base, mod)
    window_hash = polynomial_hash(text[:width], base, mod)

    last_start = len(text) - width
    highest_power = pow(base, width - 1, mod)
    positions = []
    comparisons = 0
    for start in range(last_start + 1):
        if window_hash == target_hash:
            matched, count = match_at(text, pattern, start)
            comparisons += count
            if matched:
                positions.append(start)
        if start < last_start:
            window_hash = (
                (window_hash - ord(text[start]) * highest_power) * base
                + ord(text[start + width])
            ) % mod
    return positions, comparisons


def bad_char_table(pattern: str) -> dict[str, int]:
    """Запомнить правый индекс каждого символа шаблона."""
    return {char: index for index, char in enumerate(pattern)}


def good_suffix_shifts(pattern: str) -> list[int]:
    """Вычислить сдвиг для каждого совпавшего суффикса шаблона."""
    width = len(pattern)
    shifts = [0] * (width + 1)
    borders = [0] * (width + 1)
    left, right = width, width + 1
    borders[left] = right
    while left:
        # Ищем более короткую границу, если символы перед суффиксами различны.
        while right <= width and pattern[left - 1] != pattern[right - 1]:
            if shifts[right] == 0:
                shifts[right] = right - left
            right = borders[right]
        left -= 1
        right -= 1
        borders[left] = right

    # Если суффикс целиком не выравнивается, берём его совпадение с префиксом.
    right = borders[0]
    for index in range(width + 1):
        if shifts[index] == 0:
            shifts[index] = right
        if index == right:
            right = borders[right]
    return shifts


def boyer_moore_search(text: str, pattern: str) -> SearchResult:
    """Сравнивать справа налево, выбирая больший из двух безопасных сдвигов."""
    width = len(pattern)
    if not 0 < width <= len(text):
        return [], 0
    last_positions = bad_char_table(pattern)
    suffix_shifts = good_suffix_shifts(pattern)
    positions = []
    comparisons = start = 0
    while start <= len(text) - width:
        for index in range(width - 1, -1, -1):
            char = text[start + index]
            comparisons += 1
            if pattern[index] != char:
                bad_char_shift = index - last_positions.get(char, -1)
                start += max(1, bad_char_shift, suffix_shifts[index + 1])
                break
        else:
            positions.append(start)
            start += suffix_shifts[0]
    return positions, comparisons
