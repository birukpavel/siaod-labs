"""Реализации сортировок для ЛР 4."""

from operator import index

MAX_COUNTING_BUCKETS = 1_000_001


def identity(value):
    """Ключ по умолчанию для числовых входов."""
    return value


def merge(left, right, key):
    """Слить два упорядоченных списка в новый, сохраняя порядок равных."""
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):
            result.append(right[j])
            j += 1
        else:
            result.append(left[i])
            i += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def merge_sort(values, key=identity):
    """Разделить список пополам, отсортировать половины и слить их."""
    if len(values) < 2:
        return list(values)
    middle = len(values) // 2
    left = merge_sort(values[:middle], key)
    right = merge_sort(values[middle:], key)
    return merge(left, right, key)


def stable_counting_pass(values, bucket, bucket_count):
    """Устойчиво расставить элементы по номерам корзин от 0 до bucket_count - 1."""
    ends = [0] * bucket_count
    for value in values:
        ends[bucket(value)] += 1
    for i in range(1, bucket_count):
        ends[i] += ends[i - 1]

    result = [None] * len(values)
    for value in reversed(values):
        digit = bucket(value)
        ends[digit] -= 1
        result[ends[digit]] = value
    return result


def counting_sort(values, key=identity):
    """Устойчиво отсортировать целочисленные ключи в управляемом диапазоне."""
    if not values:
        return []
    lowest = index(key(min(values, key=key)))
    highest = index(key(max(values, key=key)))
    bucket_count = highest - lowest + 1
    if bucket_count > MAX_COUNTING_BUCKETS:
        raise ValueError("Диапазон ключей слишком широк для CountingSort")
    return stable_counting_pass(values, lambda value: key(value) - lowest, bucket_count)


def radix_sort_lsd(values, key=identity):
    """Устойчиво отсортировать целочисленные ключи от младшего разряда к старшему."""
    if not values:
        return []
    lowest = index(key(min(values, key=key)))
    span = index(key(max(values, key=key))) - lowest
    result = list(values)
    place = 1
    while span >= place:
        result = stable_counting_pass(
            result, lambda value, scale=place: (key(value) - lowest) // scale % 10, 10
        )
        place *= 10
    return result


def sift_down(values, root, end, key):
    """Восстановить свойство max-кучи ниже root внутри полуинтервала [0, end)."""
    while 2 * root + 1 < end:
        child = 2 * root + 1
        right = child + 1
        if right < end and key(values[child]) < key(values[right]):
            child = right
        if not key(values[root]) < key(values[child]):
            break
        values[root], values[child] = values[child], values[root]
        root = child


def build_max_heap(values, key=identity):
    """Построить max-кучу снизу вверх на месте."""
    end = len(values)
    for root in range(end // 2 - 1, -1, -1):
        sift_down(values, root, end, key)


def heap_sort(values, key=identity):
    """Отсортировать исходный список на месте с помощью max-кучи."""
    build_max_heap(values, key)
    for end in range(len(values) - 1, 0, -1):
        values[0], values[end] = values[end], values[0]
        sift_down(values, 0, end, key)
