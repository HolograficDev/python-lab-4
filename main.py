"""
Консольная версия лабораторной работы №4 (вариант 6).

    python main.py                       - все задания (задание 3 спросит числа)
    python main.py --task 1              - только задание 1 (то же для 2, 3)
    python main.py --task 3 --numbers "5 12 -45 100 99"
    python main.py --task bench --total 500000 --workers 4
"""

from __future__ import annotations

import argparse
import sys

from generators import (
    HEAVY_ROUNDS,
    benchmark,
    circle_areas,
    first_n,
    only_two_digit,
    parse_int_line,
    random_emails,
)


def task1() -> None:
    print("--- Задание 1: площади кругов, радиусы 10..100 (первые 5) ---")
    for r, area in enumerate(first_n(circle_areas(10, 100), 5), start=10):
        print(f"r = {r:>3}  S = {area:.2f}")


def task2() -> None:
    print("--- Задание 2: случайные e-mail адреса (первые 7) ---")
    for email in first_n(random_emails(), 7):
        print(email)


def task3(line: str | None = None) -> None:
    print("--- Задание 3: двузначные числа (filter) ---")
    while True:
        text = line if line is not None else input(
            "Введите целые числа через пробел: ")
        try:
            numbers = parse_int_line(text)
            break
        except ValueError as err:
            print(f"Ошибка ввода: {err}")
            if line is not None:  # значение пришло из аргументов - не зацикливаемся
                return
    result = list(only_two_digit(numbers))
    if result:
        print("Двузначные числа:", *result)
    else:
        print("Двузначных чисел нет")


def run_benchmark(total: int, workers: int | None, rounds: int, repeats: int) -> None:
    print("--- Well-done: параллельный генератор e-mail адресов ---")
    scenarios = [("Обычная генерация", total, 0),
                 ("С нагрузкой (SHA-256 на каждый адрес)", max(total // 5, 1000), rounds)]
    for title, count, scenario_rounds in scenarios:
        s = benchmark(count, workers, scenario_rounds, repeats)
        print(f"\n{title}: адресов {s['total']}, раундов SHA-256 {s['rounds']}, "
              f"исполнителей {s['workers']}, замеров {s['repeats']} (медиана)")
        print(f"  Последовательно: {s['sequential_sec']} с")
        print(f"  Потоки:          {s['threads_sec']} с (ускорение {s['threads_speedup']}x)")
        print(f"  Процессы:        {s['processes_sec']} с (ускорение {s['processes_speedup']}x)")
        print(f"  Результаты всех режимов совпадают: {'да' if s['consistent'] else 'НЕТ'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Лабораторная работа №4, вариант 6")
    parser.add_argument("--task", choices=["1", "2", "3", "bench", "all"],
                        default="all", help="какое задание запустить")
    parser.add_argument("--numbers", help="числа для задания 3 (через пробел)")
    parser.add_argument("--total", type=int, default=1_000_000,
                        help="сколько адресов генерировать в бенчмарке")
    parser.add_argument("--workers", type=int, default=None,
                        help="число процессов/потоков в бенчмарке")
    parser.add_argument("--repeats", type=int, default=3,
                        help="число замеров в бенчмарке (берётся медиана)")
    parser.add_argument("--rounds", type=int, default=HEAVY_ROUNDS,
                        help="раундов SHA-256 в сценарии с нагрузкой")
    args = parser.parse_args(argv)

    print("Лабораторная работа №4. Вариант 6")
    try:
        if args.task in ("1", "all"):
            task1()
        if args.task in ("2", "all"):
            task2()
        if args.task in ("3", "all"):
            task3(args.numbers)
        if args.task in ("bench", "all"):
            run_benchmark(args.total, args.workers, args.rounds, args.repeats)
    except (ValueError, TypeError) as err:
        print(f"Ошибка: {err}")
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nПрервано пользователем")
        return 130
    return 0


if __name__ == "__main__":  # обязательно для multiprocessing на Windows/macOS
    sys.exit(main())
