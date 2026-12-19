"""Хеш-таблица со строковыми ключами и отдельными цепочками."""

from math import isnan


def poly_hash(key: str, mod: int) -> int:
    """Схема Горнера с основанием 31."""
    result = 0
    for char in key:
        result = (result * 31 + ord(char)) % mod
    return result


def bad_hash(key: str, mod: int) -> int:
    """Контрольный пример, игнорирующий всё после первого символа."""
    return ord(key[0]) % mod if key else 0


class HashTable:
    """В каждой корзине хранятся пары с одинаковым индексом."""

    INITIAL_CAPACITY = 8

    def __init__(
        self, capacity=INITIAL_CAPACITY, hash_fn=poly_hash, max_load_factor=0.75
    ):
        if capacity <= 0 or max_load_factor <= 0 or isnan(max_load_factor):
            raise ValueError("Ёмкость и порог загрузки должны быть положительными")
        self._buckets = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        self._limit = max_load_factor

    def __len__(self):
        return self._size

    @property
    def load_factor(self) -> float:
        """Средняя длина цепочки с учётом пустых корзин."""
        return self._size / len(self._buckets)

    def _bucket_index(self, key):
        return self._hash_fn(key, len(self._buckets))

    def put(self, key: str, value: object) -> None:
        """Заменить значение на месте либо создать новую запись."""
        bucket = self._buckets[self._bucket_index(key)]
        for index, (stored, _) in enumerate(bucket):
            if stored == key:
                bucket[index] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        while self.load_factor > self._limit:
            self._rehash()

    def get(self, key: str, default: object = None) -> object:
        """Вернуть значение либо заданный результат промаха."""
        for stored, value in self._buckets[self._bucket_index(key)]:
            if stored == key:
                return value
        return default

    def delete(self, key: str) -> None:
        """Удалить пару по ключу. Отсутствие ключа обозначается KeyError."""
        bucket = self._buckets[self._bucket_index(key)]
        for index, (stored, _) in enumerate(bucket):
            if stored == key:
                bucket.pop(index)
                self._size -= 1
                return
        raise KeyError(key)

    def _rehash(self):
        old = self._buckets
        self._buckets = [[] for _ in range(2 * len(old))]
        for bucket in old:
            for pair in bucket:
                self._buckets[self._bucket_index(pair[0])].append(pair)

    def chain_lengths(self) -> list[int]:
        """Размеры всех цепочек для гистограммы."""
        return [len(bucket) for bucket in self._buckets]

    def check_invariants(self):
        """Проверить размещение, уникальность ключей и счётчик размера."""
        seen = set()
        for index, bucket in enumerate(self._buckets):
            for key, _ in bucket:
                if self._bucket_index(key) != index or key in seen:
                    raise ValueError(f"Неверное размещение или повтор ключа {key!r}")
                seen.add(key)
        if sum(self.chain_lengths()) != self._size or self.load_factor > self._limit:
            raise ValueError("Нарушен размер или предел загрузки")
