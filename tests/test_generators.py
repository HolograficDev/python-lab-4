"""Тесты лабораторной работы №4 (вариант 6). Запуск: pytest -v"""

import math
import random
import re

import pytest

from generators import (
    TO_EMAILS,
    EmailSummary,
    benchmark,
    circle_areas,
    first_n,
    is_two_digit,
    only_two_digit,
    parallel_random_emails,
    process_pool,
    merge_summaries,
    parse_int_line,
    process_email_chunk,
    random_emails,
    summarize_parallel,
    summarize_sequential,
)
from concurrent.futures import ThreadPoolExecutor

EMAIL_RE = re.compile(r"^[A-Za-z0-9_]{8}@mail\.ru$")


# ---------- first_n ----------

def test_first_n_basic():
    assert first_n(iter(range(100)), 3) == [0, 1, 2]


def test_first_n_more_than_available():
    assert first_n(iter([1, 2]), 10) == [1, 2]


def test_first_n_errors():
    with pytest.raises(ValueError):
        first_n([1], -1)
    with pytest.raises(TypeError):
        first_n([1], "3")


# ---------- Задание 1 ----------

def test_circle_areas_count():
    assert len(list(circle_areas(10, 100))) == 91


def test_circle_areas_first_values_rounded():
    got = [f"{v:.2f}" for v in first_n(circle_areas(), 5)]
    assert got == ["314.16", "380.13", "452.39", "530.93", "615.75"]


def test_circle_areas_formula():
    values = list(circle_areas(10, 100))
    assert values[0] == pytest.approx(math.pi * 100)
    assert values[-1] == pytest.approx(math.pi * 100 ** 2)


def test_circle_areas_is_generator_lazy():
    gen = circle_areas()
    assert iter(gen) is gen
    assert next(gen) == pytest.approx(math.pi * 100)


@pytest.mark.parametrize("r_min, r_max, exc", [
    (100, 10, ValueError),
    (0, 10, ValueError),
    (-5, 10, ValueError),
    (1.5, 10, TypeError),
    (10, "100", TypeError),
    (True, 10, TypeError),
])
def test_circle_areas_errors(r_min, r_max, exc):
    with pytest.raises(exc):
        next(circle_areas(r_min, r_max))


# ---------- Задание 2 ----------

def test_random_emails_format():
    for email in first_n(random_emails(), 200):
        assert EMAIL_RE.match(email)


def test_random_emails_alphabet():
    for email in first_n(random_emails(), 100):
        assert set(email.split("@")[0]) <= set(TO_EMAILS)


def test_random_emails_is_unbounded():
    assert len(first_n(random_emails(), 20_000)) == 20_000


def test_random_emails_reproducible_with_rng():
    a = first_n(random_emails(rng=random.Random(42)), 10)
    b = first_n(random_emails(rng=random.Random(42)), 10)
    assert a == b


def test_random_emails_not_all_same():
    assert len(set(first_n(random_emails(), 50))) > 40


@pytest.mark.parametrize("kwargs", [
    {"chars": ""},
    {"login_len": 0},
    {"login_len": "8"},
    {"domain": ""},
])
def test_random_emails_errors(kwargs):
    with pytest.raises(ValueError):
        next(random_emails(**kwargs))


# ---------- Задание 3 ----------

def test_parse_int_line_ok():
    assert parse_int_line("1 22  -333   4") == [1, 22, -333, 4]


@pytest.mark.parametrize("line", ["", "   ", "1 two 3", "1.5 2"])
def test_parse_int_line_value_errors(line):
    with pytest.raises(ValueError):
        parse_int_line(line)


def test_parse_int_line_type_error():
    with pytest.raises(TypeError):
        parse_int_line(123)


@pytest.mark.parametrize("n, expected", [
    (9, False), (10, True), (99, True), (100, False),
    (-9, False), (-10, True), (-99, True), (-100, False), (0, False),
])
def test_is_two_digit(n, expected):
    assert is_two_digit(n) is expected


def test_only_two_digit():
    nums = parse_int_line("5 12 -45 100 99 7 0 10")
    assert list(only_two_digit(nums)) == [12, -45, 99, 10]


def test_only_two_digit_uses_filter():
    assert isinstance(only_two_digit([1, 22]), filter)


def test_only_two_digit_nothing_left():
    assert list(only_two_digit([1, 2, 300])) == []


# ---------- Well-done: параллельная версия ----------

def test_parallel_count_and_format():
    emails = list(parallel_random_emails(1000, workers=2, chunk_size=300))
    assert len(emails) == 1000
    assert all(EMAIL_RE.match(e) for e in emails)


def test_parallel_zero_total():
    assert list(parallel_random_emails(0, workers=2)) == []


def test_parallel_reproducible_with_seed():
    a = list(parallel_random_emails(500, workers=2, chunk_size=100, seed=7))
    b = list(parallel_random_emails(500, workers=2, chunk_size=100, seed=7))
    assert a == b


def test_parallel_result_independent_of_workers():
    a = list(parallel_random_emails(500, workers=1, chunk_size=100, seed=7))
    b = list(parallel_random_emails(500, workers=2, chunk_size=100, seed=7))
    assert a == b


def test_parallel_threads_equal_processes():
    a = list(parallel_random_emails(400, workers=2, chunk_size=100, seed=3))
    b = list(parallel_random_emails(400, workers=2, chunk_size=100, seed=3,
                                    use_threads=True))
    assert a == b


def test_parallel_window_many_chunks_keeps_order():
    """Много пакетов (больше окна 2*workers): порядок и объём сохраняются."""
    par = list(parallel_random_emails(1000, workers=2, chunk_size=50, seed=11))
    seq = []
    for i in range(20):
        seq += first_n(random_emails(rng=random.Random(11 + i)), 50)
    assert par == seq


def test_parallel_is_lazy_generator():
    gen = parallel_random_emails(100, workers=2, chunk_size=50, seed=1)
    assert iter(gen) is gen


@pytest.mark.parametrize("kwargs", [
    {"total": -1},
    {"total": 10, "chunk_size": 0},
    {"total": 10, "workers": -2},
    {"total": "10"},
    {"total": 10, "workers": 0},
])
def test_parallel_errors(kwargs):
    with pytest.raises(ValueError):
        list(parallel_random_emails(**kwargs))


def test_parallel_matches_sequential_generation():
    """Параллельный генератор выдаёт то же, что и последовательная обработка пакетов."""
    par = list(parallel_random_emails(300, workers=2, chunk_size=100, seed=5))
    seq = []
    for i in range(3):
        seq += first_n(random_emails(rng=random.Random(5 + i)), 100)
    assert par == seq


# ---------- Well-done: сводки и бенчмарк ----------

def test_summary_chunk_basic():
    s = process_email_chunk((50, 1, 0))
    assert isinstance(s, EmailSummary)
    assert s.count == 50 and len(s.preview) == 7
    assert all(EMAIL_RE.match(e) for e in s.preview)


def test_summary_rounds_change_checksum_only():
    a = process_email_chunk((50, 1, 0))
    b = process_email_chunk((50, 1, 8))
    assert a.preview == b.preview and a.checksum != b.checksum


def test_merge_summaries():
    a, b = process_email_chunk((10, 1, 0)), process_email_chunk((10, 2, 0))
    m = merge_summaries([a, b])
    assert m.count == 20 and m.preview[:7] == a.preview
    assert m.checksum == (a.checksum + b.checksum) % (1 << 64)


@pytest.mark.parametrize("make_pool", [process_pool, ThreadPoolExecutor])
def test_summarize_parallel_equals_sequential(make_pool):
    seq = summarize_sequential(1000, seed=9, chunk_size=300, rounds=2)
    with make_pool(2) as pool:
        par = summarize_parallel(1000, 9, pool, chunk_size=300, rounds=2)
    assert par == seq and par.count == 1000


def test_summarize_errors():
    with pytest.raises(ValueError):
        summarize_sequential(-1, seed=1)
    with pytest.raises(ValueError):
        summarize_sequential(10, seed=1, rounds=-1)


@pytest.mark.parametrize("rounds", [0, 2])
def test_benchmark_structure(rounds):
    stats = benchmark(total=2000, workers=2, rounds=rounds, repeats=1, chunk_size=500)
    assert stats["total"] == 2000 and stats["rounds"] == rounds
    assert stats["consistent"] is True
    for key in ("sequential_sec", "threads_sec", "processes_sec",
                "threads_speedup", "processes_speedup"):
        assert stats[key] > 0


def test_benchmark_errors():
    with pytest.raises(ValueError):
        benchmark(total=100, workers=2, repeats=0)
