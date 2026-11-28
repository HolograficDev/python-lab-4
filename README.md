# Лабораторная работа №4 — Генераторы и встроенные функции Python

**Вариант 6** · Уровень **Well-done** (включает Rare и Medium)

## Название

**Generators Lab (вариант 6)** — генератор площадей кругов, генератор
случайных e-mail адресов и фильтрация двузначных чисел.

## Описание

1. **Задание 1.** Генератор `circle_areas` возвращает площади кругов
   S = π·r² для целых радиусов от 10 до 100. Выводятся первые пять значений
   с точностью до сотых.
2. **Задание 2.** Функция-генератор `random_emails` бесконечно выдаёт адреса
   вида `xxxxxxxx@mail.ru`, где `x` — случайный символ строки
   `ascii_lowercase + ascii_uppercase + "0123456789_"` (выбор через
   `random.choice`). Выводятся первые семь адресов.
3. **Задание 3.** Пользователь вводит целые числа через пробел, программа
   оставляет только двузначные с помощью `filter` и выводит их.
   Двузначными считаются числа 10…99 и −10…−99.
4. **Well-done.** Параллельная версия генератора из задания 2 —
   `parallel_random_emails` (`ProcessPoolExecutor`, метод запуска `spawn`;
   для сравнения есть вариант на потоках). Работа делится на пакеты по 50 000
   адресов, у каждого пакета свой seed, результат выдаётся по порядку.
   Именно задание 2 выбрано для распараллеливания: генератор бесконечный и
   нагружает процессор, а задания 1 (91 значение) и 3 слишком лёгкие.
   Функция `benchmark` сравнивает последовательный, поточный и процессный режимы
   (пулы создаются один раз, прогрев, несколько замеров с чередованием порядка,
   медиана, проверка совпадения результатов) в двух сценариях: обычная
   генерация и генерация с нагрузкой (SHA-256 над каждым адресом).

Исключительные ситуации (пустой ввод, нечисловой ввод, `r_min > r_max`,
неверные параметры генераторов) обрабатываются и сопровождаются понятным
сообщением. Есть GUI на PySide6 (вкладки `QTabWidget`) и тесты на pytest.

## Структура

```
python-lab-4/
├── generators.py          # генераторы, filter, параллельная версия, бенчмарк
├── main.py                # консольный запуск
├── main_gui.py            # GUI на PySide6 (TabWidget)
├── tests/
│   └── test_generators.py # тесты pytest
├── requirements.txt
└── README.md
```

## Инструкции по запуску

Нужен Python 3.10 или новее.

```bash
git clone https://github.com/HolograficDev/python-lab-4
cd python-lab-4

python -m venv .venv
# Windows:      .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate

pip install -r requirements.txt
```

Консоль:

```bash
python main.py                                   # все задания
python main.py --task 3 --numbers "5 12 -45 100" # одно задание
python main.py --task bench --total 1000000 --workers 4 --rounds 32 --repeats 3
```

Графический интерфейс:

```bash
python main_gui.py
```

Тесты:

```bash
pytest -v
```

## Краткая справка

| Функция | Назначение |
|---|---|
| `circle_areas(r_min=10, r_max=100)` | генератор площадей кругов |
| `random_emails(chars, login_len, domain, rng)` | бесконечный генератор e-mail |
| `parse_int_line(line)` | строка «числа через пробел» → список `int` |
| `is_two_digit(n)` | признак двузначного числа |
| `only_two_digit(numbers)` | `filter` по двузначным числам |
| `first_n(iterable, n)` | первые `n` элементов (через `islice`) |
| `parallel_random_emails(total, workers, chunk_size, seed, use_threads)` | параллельный генератор |
| `process_email_chunk`, `merge_summaries` | обработка пакета и объединение сводок (`EmailSummary`) |
| `summarize_sequential`, `summarize_parallel` | последовательная и параллельная обработка пакетов |
| `benchmark(total, workers, rounds, repeats)` | время и ускорение: последовательно / потоки / процессы |
