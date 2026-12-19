"""Поиск в неубывающем массиве. Возвращаем индекс и число сравнений ключей."""


def linear_search(a: list[int], key: int) -> tuple[int, int]:
    """После i неудач ключа нет в первых i ячейках."""
    for i, value in enumerate(a):
        if value == key:
            return i, i + 1
    return -1, len(a)


def binary_search(a: list[int], key: int) -> tuple[int, int]:
    """Если ключ есть, хотя бы одно вхождение остаётся в [lo, hi]."""
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        comparisons += 1
        if a[mid] == key:
            return mid, comparisons
        comparisons += 1
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


def interpolation_search(a: list[int], key: int) -> tuple[int, int]:
    """Оценить позицию по значению. Считаем и проверки границ по ключам."""
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        left, right = a[lo], a[hi]
        comparisons += 1
        if key < left:
            break
        comparisons += 1
        if key > right:
            break
        comparisons += 1
        if left == right:
            return lo, comparisons
        pos = lo + (key - left) * (hi - lo) // (right - left)
        comparisons += 1
        if a[pos] == key:
            return pos, comparisons
        comparisons += 1
        if a[pos] < key:
            lo = pos + 1
        else:
            hi = pos - 1
    return -1, comparisons
