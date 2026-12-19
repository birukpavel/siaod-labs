"""Проверки таблицы на границах и на командах варианта."""

from random import Random

from experiments import expect
from lab08.hash_table import HashTable, bad_hash, poly_hash


def check_resize():
    """Проверить порог, обновление без роста и сохранность после переноса."""
    table = HashTable(4)
    for index, key in enumerate(("", "я", "ab")):
        table.put(key, index)
    expect(table.load_factor == 0.75, "Слишком раннее расширение")
    table.put("ab", None)
    expect(len(table) == 3 and table.get("ab", 4) is None, "Замена")
    table.put("cd", 4)
    expect(table.load_factor == 0.5 and len(table) == 4, "Удвоение")
    expect(table.get("") == 0 and table.get("я") == 1, "Перенос")
    expect(table.get("ab", 4) is None and table.get("cd") == 4, "Потеря пары")
    table.check_invariants()


def check_commands(keys, hash_fn, seed):
    """Сравнить с dict после каждой операции, включая отсутствующие ключи."""
    rng = Random(seed)
    table = HashTable(hash_fn=hash_fn)
    reference = {}
    missing = object()
    for step in range(5000):
        key = rng.choice(keys)
        operation = rng.randrange(3)
        if operation == 0:
            table.put(key, step)
            reference[key] = step
        elif operation == 1:
            if key in reference:
                table.delete(key)
                del reference[key]
            else:
                try:
                    table.delete(key)
                except KeyError as error:
                    expect(error.args == (key,), "Неверный ключ ошибки")
                else:
                    raise ValueError("Ожидался KeyError")
        table.check_invariants()
        expect(len(table) == len(reference), "Размер расходится с dict")
        expect(table.get(key, missing) == reference.get(key, missing), "Результат get")
    for key in keys:
        expect(table.get(key, missing) == reference.get(key, missing), "Итог сверки")


def self_check(keys, seed):
    """Граничные случаи и два прогона одной серии операций."""
    check_resize()
    expect(poly_hash("ab", 101) == (97 * 31 + 98) % 101, "Полином")
    for function in (poly_hash, bad_hash):
        check_commands(keys[:200], function, seed)
    table = HashTable()
    for index, key in enumerate(keys):
        table.put(key, index)
    table.check_invariants()
    reference = {key: i for i, key in enumerate(keys)}
    expect(len(table) == len(reference), "Число различных ключей")
    for key, value in reference.items():
        expect(table.get(key) == value, "Итоговое значение")
    print(f"self_check: OK, записей {len(keys)}, уникальных {len(table)}")
