# Навигация по «Дипломке»

Начни с нужной строки таблицы. Маршруты приложения собраны в courses/urls.py, модели в courses/models.py.

| Задача | Точка входа |
|---|---|
| Вход и регистрация | config/urls.py, courses/accounts.py |
| Группы, вступление, оценки | courses/classroom.py, модели Course и Enrollment |
| Редактирование материалов | courses/course_catalog.py, courses/views.py, модели Assignment и Stage |
| Сдача этапа и обратная связь | маршрут stage → courses/views.py (stage), модели Attempt и Review. Начни проверку с courses/tests.py (WorkshopTest). |
| Отчёт апробации и CSV | маршрут pilot_report → courses/pilot_report.py |

Шаблон уточняй по вызову render в обработчике. Если путь изменился, исправь соответствующую строку. При наличии Serena сначала проверь заметку по задаче, затем найди нужный символ. GitNexus используй для вопросов о зависимостях. Команды запуска сайта см. в README.md, подключение инструментов — в docs/tools.md.
