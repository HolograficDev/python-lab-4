"""
Лабораторная работа №4, вариант 6.
Функции-генераторы и встроенные функции Python.

Задание 1: генератор площадей кругов (радиусы 10..100).
Задание 2: бесконечный генератор случайных e-mail адресов.
Задание 3: фильтрация двузначных чисел с помощью filter.
Well-done: параллельная (процессы/потоки) версия генератора e-mail адресов.
"""

from __future__ import annotations

import math
import multiprocessing
import os
import random
import secrets
from collections import deque
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from itertools import islice
from statistics import median
from time import perf_counter
from string import ascii_lowercase, ascii_uppercase
from typing import Iterable, Iterator

# --------------------------------------------------------------------------
# Общие вспомогательные вещи
# --------------------------------------------------------------------------

#: Алфавит из условия задания 2.
TO_EMAILS = ascii_lowercase + ascii_uppercase + "0123456789_"
#: Домен и длина «логина» из условия задания 2 (xxxxxxxx@mail.ru).
EMAIL_DOMAIN = "mail.ru"
EMAIL_LOGIN_LEN = 8


def first_n(iterable: Iterable, n: int) -> list:
    """Взять первые n значений из любого итерируемого объекта."""
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("n должно быть целым числом")
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    return list(islice(iterable, n))


# --------------------------------------------------------------------------
# Задание 1. Площади кругов с радиусами от 10 до 100
# --------------------------------------------------------------------------

def circle_areas(r_min: int = 10, r_max: int = 100) -> Iterator[float]:
    """
    Генератор площадей кругов S = pi * r^2 для целых радиусов r = r_min..r_max
    (включая обе границы, шаг 1).

    Исключения:
        TypeError  - границы не являются целыми числами;
        ValueError - радиус не положителен или r_min > r_max.
    """
    for name, value in (("r_min", r_min), ("r_max", r_max)):
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"{name} должно быть целым числом")
    if r_min <= 0:
        raise ValueError("Радиус должен быть положительным")
    if r_min > r_max:
        raise ValueError("r_min не должно быть больше r_max")

    for r in range(r_min, r_max + 1):
        yield math.pi * r ** 2


# --------------------------------------------------------------------------
# Задание 2. Бесконечный генератор случайных e-mail адресов
# --------------------------------------------------------------------------

def random_emails(
    chars: str = TO_EMAILS,
    login_len: int = EMAIL_LOGIN_LEN,
    domain: str = EMAIL_DOMAIN,
    rng: random.Random | None = None,
) -> Iterator[str]:
    """
    Бесконечный генератор адресов вида ``xxxxxxxx@mail.ru``, где x - случайный
    символ из строки ``chars`` (выбирается функцией choice).

    ``rng`` - необязательный экземпляр random.Random (нужен, чтобы получать
    воспроизводимые последовательности в тестах и в параллельной версии).
    """
    if not chars:
        raise ValueError("Строка символов не должна быть пустой")
    if not isinstance(login_len, int) or login_len <= 0:
        raise ValueError("Длина логина должна быть положительным целым числом")
    if not domain:
        raise ValueError("Домен не должен быть пустым")

    choice = (rng or random).choice
    suffix = "@" + domain
    while True:  # количество адресов не ограничено
        yield "".join(choice(chars) for _ in range(login_len)) + suffix


# --------------------------------------------------------------------------
# Задание 3. Двузначные числа с помощью filter
# --------------------------------------------------------------------------

def parse_int_line(line: str) -> list[int]:
    """
    Разобрать строку «целые числа через пробел» в список int.

    Исключения:
        TypeError  - передана не строка;
        ValueError - строка пустая или в ней есть не целое число.
    """
    if not isinstance(line, str):
        raise TypeError("Ожидается строка")
    tokens = line.split()
    if not tokens:
        raise ValueError("Не введено ни одного числа")
    result = []
    for token in tokens:
        try:
            result.append(int(token))
        except ValueError:
            raise ValueError(f"«{token}» не является целым числом") from None
    return result


def is_two_digit(n: int) -> bool:
    """Двузначное число: 10..99 (и -10..-99 - знак не считается цифрой)."""
    return 10 <= abs(n) <= 99


def only_two_digit(numbers: Iterable[int]) -> Iterator[int]:
    """Оставить только двузначные числа (используется функция filter)."""
    return filter(is_two_digit, numbers)


# --------------------------------------------------------------------------
# Well-done. Параллельная версия генератора e-mail адресов (задание 2)
# --------------------------------------------------------------------------
# Идея: общее количество адресов делится на «пакеты» (chunk). Каждый пакет
# генерирует отдельный процесс (или поток) со своим датчиком случайных чисел
# random.Random(seed + номер_пакета). Результаты собираются по порядку, поэтому
# при заданном seed итог не зависит ни от числа процессов, ни от режима.
#
# Параллелить имеет смысл именно генератор из задания 2: он бесконечный и
# CPU-bound. Задания 1 и 3 слишком лёгкие - накладные расходы на запуск
# процессов были бы больше пользы.

DEFAULT_CHUNK = 50_000
HEAVY_ROUNDS = 32          # «нагрузочный» сценарий: SHA-256 над каждым адресом
MASK64 = (1 << 64) - 1
PREVIEW = 7                # сколько первых адресов хранить в сводке


def default_workers() -> int:
    """Число доступных CPU (с учётом ограничений процесса, если они есть)."""
    count = os.cpu_count() or 1
    if hasattr(os, "sched_getaffinity"):
        count = min(count, len(os.sched_getaffinity(0)))
    return count


def process_pool(workers: int) -> ProcessPoolExecutor:
    """
    Пул процессов с методом запуска spawn: он одинаков на Windows, Linux и
    macOS и безопасен, когда в программе уже есть потоки (в отличие от fork).
    """
    return ProcessPoolExecutor(max_workers=workers,
                               mp_context=multiprocessing.get_context("spawn"))


def _check_params(total: int, chunk_size: int, workers: int, rounds: int = 0) -> None:
    for name, value, low in (("total", total, 0), ("chunk_size", chunk_size, 1),
                             ("workers", workers, 1), ("rounds", rounds, 0)):
        if not isinstance(value, int) or isinstance(value, bool) or value < low:
            raise ValueError(f"{name} должно быть целым числом >= {low}")


def _make_tasks(total: int, chunk_size: int, seed: int | None,
                rounds: int = 0) -> list[tuple[int, int, int]]:
    """Разбить работу на пакеты: (сколько адресов, seed пакета, раунды SHA-256)."""
    base = secrets.randbits(63) if seed is None else seed
    return [(min(chunk_size, total - start), base + i, rounds)
            for i, start in enumerate(range(0, total, chunk_size))]


def _emails_chunk(task: tuple[int, int, int]) -> list[str]:
    """Сгенерировать один пакет адресов (выполняется в процессе/потоке)."""
    count, seed, _ = task
    return first_n(random_emails(rng=random.Random(seed)), count)


def parallel_random_emails(
    total: int,
    workers: int | None = None,
    chunk_size: int = DEFAULT_CHUNK,
    seed: int | None = None,
    use_threads: bool = False,
) -> Iterator[str]:
    """
    Параллельный генератор: выдаёт ровно ``total`` случайных e-mail адресов
    (в том же порядке, что и последовательная версия с тем же seed).

    workers     - число процессов/потоков (по умолчанию - число CPU);
    chunk_size  - размер пакета, который генерирует один исполнитель;
    seed        - если задан, результат воспроизводим;
    use_threads - True: ThreadPoolExecutor (из-за GIL ускорения не даёт),
                  False: ProcessPoolExecutor.
    """
    workers = default_workers() if workers is None else workers
    _check_params(total, chunk_size, workers)
    tasks = iter(_make_tasks(total, chunk_size, seed))
    pending: deque = deque()
    pool = ThreadPoolExecutor(max_workers=workers) if use_threads else process_pool(workers)
    with pool:
        try:
            # В работе одновременно не более 2 * workers пакетов: память не
            # растёт, даже если total очень велик, а порядок пакетов сохраняется.
            for task in islice(tasks, 2 * workers):
                pending.append(pool.submit(_emails_chunk, task))
            while pending:
                chunk = pending.popleft().result()
                task = next(tasks, None)
                if task is not None:
                    pending.append(pool.submit(_emails_chunk, task))
                yield from chunk
        finally:
            for future in pending:
                future.cancel()


# ----- «сводка» вместо полного списка: так передача данных между процессами
# ----- не съедает выигрыш от параллелизма (так же делают в бенчмарке ниже)

@dataclass(frozen=True)
class EmailSummary:
    """Итог обработки пакета (или всех пакетов): объём, первые адреса, контрольная сумма."""
    count: int
    preview: tuple[str, ...]
    checksum: int


def process_email_chunk(task: tuple[int, int, int]) -> EmailSummary:
    """
    Сгенерировать пакет адресов и свернуть его в EmailSummary.
    rounds > 0 добавляет к каждому адресу rounds раз SHA-256
    (искусственная CPU-нагрузка для «тяжёлого» сценария).
    """
    count, seed, rounds = task
    emails = random_emails(rng=random.Random(seed))
    preview: list[str] = []
    checksum = 0
    for email in islice(emails, count):
        if len(preview) < PREVIEW:
            preview.append(email)
        value = email.encode()
        for _ in range(rounds):
            value = sha256(value).digest()
        checksum += int.from_bytes(value[:8], "big")
    return EmailSummary(count, tuple(preview), checksum & MASK64)


def merge_summaries(parts: Iterable[EmailSummary]) -> EmailSummary:
    """Объединить сводки пакетов (в порядке пакетов)."""
    count = checksum = 0
    preview: list[str] = []
    for part in parts:
        count += part.count
        preview.extend(part.preview[:PREVIEW - len(preview)])
        checksum += part.checksum
    return EmailSummary(count, tuple(preview), checksum & MASK64)


def summarize_sequential(total: int, seed: int, chunk_size: int = DEFAULT_CHUNK,
                         rounds: int = 0) -> EmailSummary:
    """Последовательная обработка: пакеты по очереди в одном процессе."""
    _check_params(total, chunk_size, 1, rounds)
    return merge_summaries(map(process_email_chunk,
                               _make_tasks(total, chunk_size, seed, rounds)))


def summarize_parallel(total: int, seed: int, executor: Executor,
                       chunk_size: int = DEFAULT_CHUNK, rounds: int = 0) -> EmailSummary:
    """Параллельная обработка на уже созданном пуле (процессов или потоков)."""
    _check_params(total, chunk_size, 1, rounds)
    tasks = _make_tasks(total, chunk_size, seed, rounds)
    return merge_summaries(executor.map(process_email_chunk, tasks))


def benchmark(total: int = 1_000_000, workers: int | None = None, rounds: int = 0,
              repeats: int = 3, chunk_size: int = DEFAULT_CHUNK, seed: int = 1) -> dict:
    """
    Сравнить последовательный, поточный и процессный режимы.

    Методика (как принято для честных замеров):
      * пулы создаются один раз, их запуск не входит в замер;
      * перед замером - один прогревочный прогон каждого режима;
      * делается ``repeats`` замеров, порядок режимов чередуется;
      * берётся медиана времён;
      * результаты всех режимов должны совпасть (проверка корректности).
    """
    workers = default_workers() if workers is None else workers
    _check_params(total, chunk_size, workers, rounds)
    if not isinstance(repeats, int) or repeats < 1:
        raise ValueError("repeats должно быть целым числом >= 1")

    samples: dict[str, list[float]] = {"sequential": [], "threads": [], "processes": []}
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as threads, \
            process_pool(workers) as processes:
        runners = {
            "sequential": lambda: summarize_sequential(total, seed, chunk_size, rounds),
            "threads": lambda: summarize_parallel(total, seed, threads, chunk_size, rounds),
            "processes": lambda: summarize_parallel(total, seed, processes, chunk_size, rounds),
        }
        names = list(runners)
        for iteration in range(repeats + 1):          # 0-я итерация - прогрев
            for name in (names if iteration % 2 == 0 else reversed(names)):
                started = perf_counter()
                results[name, iteration] = runners[name]()
                elapsed = perf_counter() - started
                if iteration > 0:
                    samples[name].append(elapsed)

    reference = results["sequential", 0]
    consistent = all(r == reference for r in results.values())
    t_seq, t_thr, t_prc = (median(samples[n]) for n in names)
    return {
        "total": total, "rounds": rounds, "workers": workers, "repeats": repeats,
        "sequential_sec": round(t_seq, 3),
        "threads_sec": round(t_thr, 3),
        "processes_sec": round(t_prc, 3),
        "threads_speedup": round(t_seq / t_thr, 2),
        "processes_speedup": round(t_seq / t_prc, 2),
        "consistent": consistent,
    }
