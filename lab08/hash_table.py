"""Строковая хеш-таблица с отдельными цепочками."""

from collections.abc import Callable
from math import isnan


def poly_hash(key: str, mod: int) -> int:
    """Посчитать остаток полинома по схеме Горнера."""
    result = 0
    for char in key:
        result = (31 * result + ord(char)) % mod
    return result


def bad_hash(key: str, mod: int) -> int:
    """Контрольная функция для эксперимента, учитывает только первый символ."""
    return (ord(key[0]) if key else 0) % mod


class HashTable:
    """Хранить пары (ключ, значение) в списках по номеру бакета."""

    INITIAL_CAPACITY = 8

    def __init__(
        self,
        capacity: int = INITIAL_CAPACITY,
        hash_fn: Callable[[str, int], int] = poly_hash,
        max_load_factor: float = 0.75,
    ) -> None:
        if capacity <= 0 or max_load_factor <= 0 or isnan(max_load_factor):
            raise ValueError("Ёмкость и порог загрузки должны быть положительными")
        self._buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        self._max_load_factor = max_load_factor

    @property
    def load_factor(self) -> float:
        """Текущая загрузка α = число ключей / число бакетов."""
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        """Добавить пару или обновить значение единственного ключа."""
        capacity = len(self._buckets)
        bucket = self._buckets[self._hash_fn(key, capacity)]
        for index, (existing, _) in enumerate(bucket):
            if existing == key:
                bucket[index] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        if self.load_factor > self._max_load_factor:
            capacity *= 2
            while self._size / capacity > self._max_load_factor:
                capacity *= 2
            self._rehash(capacity)

    def get(self, key: str, default: object = None) -> object:
        """Найти ключ внутри его цепочки или вернуть default."""
        bucket = self._buckets[self._hash_fn(key, len(self._buckets))]
        for existing, value in bucket:
            if key == existing:
                return value
        return default

    def delete(self, key: str) -> None:
        """Удалить пару или вызвать KeyError при отсутствии ключа."""
        bucket = self._buckets[self._hash_fn(key, len(self._buckets))]
        for index, (existing, _) in enumerate(bucket):
            if key == existing:
                del bucket[index]
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size

    def _rehash(self, capacity: int) -> None:
        """Переложить пары в бакеты новой ёмкости без повторной вставки."""
        buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        for bucket in self._buckets:
            for key, value in bucket:
                buckets[self._hash_fn(key, capacity)].append((key, value))
        self._buckets = buckets

    def chain_lengths(self) -> list[int]:
        """Вернуть длины всех цепочек, включая пустые."""
        return [len(bucket) for bucket in self._buckets]
