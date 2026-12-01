# Инструменты дипломного проекта

Обновите локальную копию проекта. В Windows откройте PowerShell в папке с manage.py.

## Навигация Codex

Карта основных функций находится в AGENTS.md. Для расширенной навигации проект содержит .codex/config.toml с двумя MCP-серверами. Для Windows нужны uv и Node.js (версия 24.11 или более новая поддерживаемая LTS). Если их ещё нет, установите их и откройте новое окно PowerShell:

```powershell
winget install -e --id astral-sh.uv
winget install -e --id OpenJS.NodeJS.LTS
```

Первичная подготовка в папке проекта:

```powershell
uv tool run --python 3.13 --from serena-agent serena init
npx -y gitnexus analyze --index-only
```

Откройте эту папку в локальном Codex как доверенный проект. Команда /mcp показывает состояние серверов. Для первой проверки попросите: «Используй Serena, сохрани краткую заметку о сдаче этапа, затем найди обработчик stage». Для проверки графа попросите: «Используй GitNexus и найди зависимости обработчика stage». После изменения кода обновите индекс той же командой analyze. При работе на другом компьютере индекс строится заново.

Исходники: [Serena](https://github.com/oraios/serena), [GitNexus](https://github.com/abhigyanpatwari/GitNexus).

## Django

В существующем виртуальном окружении обновите зависимости и проверьте конфигурацию:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
```

[django-htmx](https://github.com/adamchainz/django-htmx) подключён в настройках Django. Обработчикам доступно request.htmx, а шаблоны могут подключать клиент через теги django_htmx. Добавляйте частичное обновление только для нужной страницы.

## Исследование

Установите приложения один раз на компьютере, где будете работать с литературой и результатами:

```powershell
winget install -e --id DigitalScholar.Zotero
winget install -e --id JASP.JASP
```

В [Zotero](https://github.com/zotero/zotero) заведите коллекцию источников по теме диплома. В [JASP](https://github.com/jasp-stats/jasp-desktop) откройте обезличенный CSV из отчёта апробации и сопоставьте входную и итоговую работы одних и тех же учеников.
