# Мини-фреймворк для тестовых сценариев (Python 3.12)

**Цель:** показать расширяемую архитектуру для запуска тестов из декларативных данных (YAML) с поддержкой адаптеров.

## Что внутри
- `framework/` — ядро фреймворка и адаптеры
  - `adapters/base.py` — базовый класс адаптера и реестр
  - `adapters/http_time.py` — адаптер проверки времени через HTTP
  - `adapters/cpu_load.py` — адаптер контроля загрузки CPU
  - `runner.py` — запуск
- `tests/tests.yaml` — декларативное описание тестов (есть позитивные и негативные)
- `results/` — JSON-результаты прогонов
- `logs/` — подробные логи каждого прогона
- `requirements.txt` — зависимости (`requests`, `PyYAML`, `psutil`)

## Установка
```bash
python3.12 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Запуск
```bash
python -m framework.runner --tests tests/tests.yaml
```

Доп.параметры:
```bash
python -m framework.runner --tests tests/tests.yaml --fail-fast      # остановка на первом провале
python -m framework.runner --tests tests/tests.yaml --result-json results/out.json
python -m framework.runner --tests tests/tests.yaml --log-file logs/run.log
```

## Архитектура
- Тесты описываются в YAML: у каждого сценария есть `type` (имя адаптера) и `params`.
- Адаптеры регистрируются через декоратор `@register_adapter("имя")`.
- Каждый адаптер реализует метод `run(self, **params) -> (passed: bool, details: dict)`.
- Фреймворк:
  1. Загружает YAML
  2. Для каждого теста находит адаптер по `type`
  3. Запускает тест и собирает результаты
  4. Не прерывается при ошибках (если не включён `--fail-fast`)
  5. Пишет лог и JSON-результат

## Описание адаптеров
### 1) `http_time`
Делает HTTP-запрос к эндпоинту времени и сравнивает с «локальным» временем.
Параметры:
- `url` — URL (по умолчанию `https://worldtimeapi.org/api/timezone/Asia/Novosibirsk`)
- `json_path` — путь до поля с unix-временем или ISO-строкой (по умолчанию `unixtime`)
- `threshold_seconds` — максимальная допустимая разница в секундах (по умолчанию `5`)

Адаптер пытается:
1) Прочитать целочисленное поле `unixtime`
2) Либо извлечь ISO-время из поля `datetime`

### 2) `cpu_load`
Измеряет загрузку CPU за заданный интервал и проверяет, что max/avg не превышают порог.
Параметры:
- `threshold_percent` — допустимый максимум в % (default: 50)
- `duration_seconds` — длительность измерения (default: 30)
- `interval_seconds` — шаг опроса (default: 1)
- `mode` — `max` (по умолчанию) или `avg` — каким показателем сравнивать порог

> В тестах включены как позитивные, так и негативные кейсы (см. `tests/tests.yaml`).

## Примечания по заданию
- Python 3.12
- Позитивные и негативные тесты включены
- Реализовано два адаптера
- Декларативные сценарии в YAML
- Логи и JSON-результаты удобны для CI (например, Jenkins)
