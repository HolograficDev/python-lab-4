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


