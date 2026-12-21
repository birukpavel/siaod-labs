"""Поиск в массивах, отсортированных по неубыванию."""

SearchResult = tuple[int, int]


def linear_search(values: list[int], key: int) -> SearchResult:
    """Вернуть индекс первого совпадения или -1 и число сравнений с ключом."""
    for position, value in enumerate(values):
        if value == key:
            return position, position + 1
    return -1, len(values)


def binary_search(values: list[int], key: int) -> SearchResult:
    """Сохранять возможное вхождение в замкнутом отрезке [lo, hi]."""
    lo, hi = 0, len(values) - 1
    comparisons = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        value = values[mid]
        comparisons += 1
        if key == value:
            return mid, comparisons
        comparisons += 1
        if key < value:
            hi = mid - 1
        else:
            lo = mid + 1
    return -1, comparisons


def interpolation_search(values: list[int], key: int) -> SearchResult:
    """Оценивать позицию по значениям на краях текущего отрезка."""
    lo, hi = 0, len(values) - 1
    comparisons = 0
    while lo <= hi:
        low_value, high_value = values[lo], values[hi]
        comparisons += 1
        if key < low_value:
            break
        comparisons += 1
        if key > high_value:
            break
        span = high_value - low_value
        if span == 0:
            # Обе проверки уже подтвердили равенство ключа значению отрезка.
            return lo, comparisons
        mid = lo + (key - low_value) * (hi - lo) // span
        value = values[mid]
        comparisons += 1
        if key == value:
            return mid, comparisons
        comparisons += 1
        if key < value:
            hi = mid - 1
        else:
            lo = mid + 1
    return -1, comparisons
