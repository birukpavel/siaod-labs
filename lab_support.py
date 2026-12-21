"""Паспорт варианта и методика измерений для лабораторных 6–8."""

import argparse
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

MANIFEST = Path(__file__).parent / "data" / "generated" / "manifest.json"
REPEATS = 5


def load_seed(variant: int) -> int:
    """Сверить вариант запуска и формулу seed с паспортом."""
    passport = json.loads(MANIFEST.read_text(encoding="utf-8"))
    seed = 30 + variant
    if (passport["variant"], passport["seed"]) != (variant, seed):
        raise ValueError(f"В паспорте данных указан вариант {passport['variant']}")
    return seed


def prepare_lab(description: str | None, folder: str, check):
    """Разобрать параметры, сверить паспорт и выполнить самопроверку."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--variant", type=int, default=2)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=Path(folder) / "figures")
    args = parser.parse_args()
    seed = load_seed(args.variant)
    check(seed)
    print("self_check: OK")
    return args, seed


def require(condition: bool, message: str) -> None:
    """Проверка, которая работает и при python -O."""
    if not condition:
        raise AssertionError(message)


def median_ms(prepare, verify=None) -> float:
    """Прогреть пакет и взять медиану. Подготовка и сверка идут вне таймера."""
    timings = []
    for _ in range(REPEATS + 1):
        run = prepare()
        start = perf_counter()
        result = run()
        timings.append((perf_counter() - start) * 1_000)
        if verify is not None:
            verify(result)
    return median(timings[1:])


def save_results(out: Path, seed: int, **results) -> None:
    """Записать измерения вместе с параметрами окружения."""
    out.mkdir(parents=True, exist_ok=True)
    data = {
        "variant": seed - 30,
        "seed": seed,
        "repeats": REPEATS,
        "python": platform.python_version(),
        "platform": platform.platform(),
        **results,
    }
    (out / "results.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
