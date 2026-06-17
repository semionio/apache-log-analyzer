Apache Log Analyzer

Веб-приложение для анализа логов веб-сервера Apache.

Функциональность:
- парсинг логов Apache (Common Log Format и Combined Log Format);
- хранение данных в PostgreSQL;
- фильтрация по IP-адресу, дате, статусу ответа;
- группировка по IP-адресам и по датам;
- экспорт данных в JSON;
- веб-интерфейс на HTML, CSS, JavaScript;
- REST API на FastAPI;
- автоматический парсинг по расписанию (каждые 15 минут).

Технологии:
- Python 3.14;
- FastAPI;
- PostgreSQL 17;
- SQLAlchemy;
- HTML5, CSS3, JavaScript (Fetch API);
- APScheduler.

Инструкция по запуску:
1. Установить PostgreSQL и создать базу данных apache_logs.
2. Клонировать репозиторий или скачать архив с кодом.
3. Установить зависимости: pip install -r requirements.txt.
4. Отредактировать файл config.ini, указав пароль от PostgreSQL.
5. Поместить файлы логов в папку logs.
6. Запустить приложение: python main.py.
7. Открыть в браузере: http://localhost:8000.

Устранение неполадок:
- при ошибке No module named 'fastapi' выполнить pip install -r requirements.txt;
- при ошибке подключения к PostgreSQL проверить запуск службы, пароль в config.ini и наличие базы данных apache_logs;
- при ошибке Found 0 log files проверить наличие файлов в папке logs и маску в config.ini.

Автор: Зинченко Семён Сергеевич, группа 9-ПРГ401, НГУЭУ.
