# Agent workspace configuration

[English](README.en.md)

## Установка Codex

Требуются Git и Python 3.10 или новее. В корне клона выполните

```sh
python scripts/setup.py check
python scripts/setup.py apply
python scripts/setup.py check
```

Команда устанавливает [правила](harness/AGENTS.md), [три роли](harness/agents), два инструмента и пять навыков. [Project Memory](harness/skills/project-memory/SKILL.md) сохраняет в проекте решения, основания и ссылки на материалы для следующей сессии. [Efficient Execution](harness/skills/efficient-execution/SKILL.md) помогает сократить число обращений к модели при работе с большими файлами и повторяющимися задачами. [Clear Writing](harness/skills/clear-writing/SKILL.md) помогает редактировать тексты, [Product Work](harness/skills/product-work/SKILL.md) поддерживает продуктовые решения, а [Codex Setup](harness/skills/codex-setup/SKILL.md) помогает перенести и сверить комплект. Модели ролей должны быть доступны в вашем клиенте. Проверьте навыки в новом чате.

`check` возвращает 0 при совпадении, 1 при различиях и 2 при конфликтах. При конфликте установка ничего не меняет. Сначала сравните свои файлы с поставкой и отдельно сохраните нужные правки. Сторонние файлы и устаревшие копии автоматически не удаляются. Для отката используйте `python scripts/setup.py rollback ID` с идентификатором из вывода apply. Более поздние правки блокируют откат.

По умолчанию используется CODEX_HOME или ~/.codex. Для проверки в отдельной папке задайте `--codex-home PATH/.codex`. Для доверенного личного набора добавьте `--personal PATH` к check и apply. Скрипт проверяет SHA-256 по manifest.json и устанавливает файлы из payload в skills, tools и соседний каталог .agents/skills. При нестандартном имени домашней папки каталог .agents создаётся внутри неё. Локальные копии и список управляемых файлов лежат в .codex-setup. Пароли, config.toml и история не переносятся.

[Правила Claude Code](harness/claude/CLAUDE.md) объедините с локальными инструкциями вручную, сохранив оригинал.

## Отдельные инструменты

- [Расчёт валовой прибыли, маржи, CAC и окупаемости когорты](harness/tools/product-work/metrics.py)
- Для локального сбора комментариев сохраните [шаблон](harness/tools/visual-review-page/page.html) как `index.html` в отдельной папке, замените примеры и запустите `python harness/tools/visual-review-page/serve.py PATH` с путём к этой папке.

При обновлении удаляйте только подтверждённые настройки и обработчики старой поставки. [Unsnooze](unsnooze/README.md) устанавливается отдельно. Встроенными инструментами и плагинами управляет клиент.

## Поддержка

После разрешённых изменений выполните

```sh
python scripts/sync-local.py
python scripts/sync-local.py --check
python -m unittest discover -s tests
```

Источник по умолчанию — локальный каталог Codex. Задайте другой каталог через `--codex-home PATH`. Скрипт экспортирует переносимые правила и файлы из списка `PAYLOAD`. Проверьте изменения перед публикацией. Личные данные, отчёты и резервные копии остаются локальными. Для отката используйте сохранённые оригиналы или историю Git. Активацию проверяйте в новом сеансе.
