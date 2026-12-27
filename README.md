# Zawet AI

Когда мне попадается навык на GitHub, я хочу сначала прочитать его инструкции и посмотреть, какие скрипты он принесёт в проект. В Zawet AI это можно сделать до установки, а потом выбрать, куда положить файлы — в Codex, Claude Code или Cursor.

**[Скачать для Windows x64](https://github.com/YTOUY/zawet-ai/releases/latest/download/ZawetAI-Setup.exe)** · [Запустить без установки](https://github.com/YTOUY/zawet-ai/releases/latest/download/ZawetAI.exe) · [Сайт](https://zawetqq.rest/ai/) · [Канал](https://t.me/zawetqq) · [Помощь](https://t.me/zawet_ai/10)

![Каталог навыков](docs/skills.png)

## Первый запуск

1. Скачай один из двух EXE. Сборка без цифровой подписи. Контрольные суммы лежат в [релизе](https://github.com/YTOUY/zawet-ai/releases/latest). Для проверки в PowerShell выполни `Get-FileHash .\ZawetAI.exe`, подставив имя своего файла.
2. Установщик копирует программу в `%LOCALAPPDATA%\ZawetAI\bin` и добавляет ярлык в меню «Пуск». Обычный EXE запускается сразу. Внутри один и тот же файл, режим установки определяется суффиксом `-Setup`. Если переименовал файл, запусти его с параметром `--install`.
3. Загляни в «Система». Для загрузки навыка нужен Git в PATH. Для чата с Ollama запусти сервер и укажи имя скачанной модели. Для видео установи FFmpeg с libx264.
4. Открой Unslop или найди другой навык на [skills.sh](https://skills.sh). Прочитай SKILL.md, переключись на скрипты в списке файлов и проверь источник. Сторонние навыки могут предлагать агенту выполнять команды. Устанавливай только те, которым доверяешь.
5. Нажми «Установить или обновить» и перезапусти агента. Если ты правил локальную копию, приложение не перезапишет её при обновлении.

Каталог содержит снимок из 47 записей. Поиск обращается к skills.sh. Для просмотра нужен доступ к GitHub. Загрузка идёт из основной ветки репозитория, поэтому навык из нестандартной ветки может не найтись. Файлы больше 120 КБ показываются частично. Наличие навыка в каталоге не означает, что он проверен автором приложения.

## Что попробовать

| Задача | Как это работает |
| --- | --- |
| Сравнить ответы | В «Модели и API» укажи модель и ключ. В чате отметь несколько провайдеров. Можно вызвать их одновременно или по очереди до первого ответа. Продолжение диалога использует первый успешный ответ. |
| Оценить расходы | Задай стоимость входных и выходных токенов за миллион. История показывает оценку по данным ответа. Тарифы кеширования и скидки не учитываются. |
| Подключить MCP | Zawet AI вызывает установленный Codex CLI. В списке есть документация OpenAI, Context7 и GitHub. Для некоторых серверов нужно дополнительно войти в аккаунт. |
| Найти проекты | AI Radar отбирает репозитории по ключевым словам из недельной подборки GitHub Trending. Открой раздел или обнови его вручную. При сбое используется предыдущая подборка, если она есть. |
| Передать контекст | Выбери папку с кодом и задай лимит. Получишь Markdown с фрагментами файлов и список самых крупных исходников. Проверь текст вручную, фильтр не гарантирует удаление всех секретов. |
| Подготовить дизайн | Из скриншота получишь палитру, оценку контраста, CSS и DESIGN.md с цветами. Шрифты и структуру страницы этот режим не определяет. |
| Сделать ролик | Добавь до 12 изображений, выбери порядок, длительность кадра и формат. Получишь MP4 без звука с плавным приближением. |
| Передать сайт | Подготовь статическую сборку с index.html. Проверь список файлов. SFTP создаст новую папку на известном SSH-хосте из known_hosts. Веб-сервер, DNS и SSL настраиваются отдельно. |

![Цвета из макета](docs/design.png)

## Telegram

Понадобится отдельный бот без webhook и других клиентов polling. Не подключай сюда бота, который уже обслуживает канал. Введи токен и свой числовой Telegram ID. Подключение действует, пока работает приложение. Отправь в личку боту `/ask Какие модули есть в проекте?` и нажми «Обновить» в разделе Telegram.

Запрос нужно разрешить на компьютере. Codex запускается с `--sandbox read-only` в выбранной папке. Облачный провайдер получает только вопрос. Ответ до 3800 символов уйдёт владельцу в Telegram. Не разрешай передачу конфиденциальной информации. Команда `/stop` очищает очередь ожидающих задач, она не прерывает уже запущенный процесс.

## Локальный API

В «Модели и API» скопируй локальный ключ и адрес. Сервер слушает только 127.0.0.1. Обычно порт 17846, при конфликте он меняется. Пример для PowerShell, ключ заранее запиши в переменную окружения ZAWET_KEY.

~~~powershell
$base = 'http://127.0.0.1:17846/v1'
$headers = @{ Authorization = "Bearer $env:ZAWET_KEY" }
$models = Invoke-RestMethod "$base/models" -Headers $headers
$models.data
$body = @{
  model = 'Ollama/llama3.2'
  messages = @(@{ role='user'; content='Explain CSS grid in one sentence.' })
} | ConvertTo-Json -Depth 6
Invoke-RestMethod "$base/chat/completions" -Method Post -ContentType 'application/json' -Headers $headers -Body $body
~~~

Поддерживаются текстовые запросы без стриминга, одна настроенная модель на каждого провайдера. Список показывает настройки, а не доступность удалённого сервиса. Вызовы облачных моделей оплачиваются по тарифам твоего провайдера.

## Где хранятся данные

Ключи зашифрованы через Windows DPAPI. История чата и кеш предпросмотра хранятся на диске без шифрования в `%LOCALAPPDATA%\ZawetAI\data`. Выйди из приложения перед удалением этой папки. Для удаления программы убери папку bin и ярлык из меню «Пуск». Установленные навыки и настройки MCP останутся у агентов. Их можно удалить заранее из интерфейса.

## Сборка из исходников

Windows x64, Python 3.11. Интерфейс открывается в окне Edge или Chrome, при их отсутствии — в браузере по умолчанию.

~~~powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tests/test_app.py -v
.venv\Scripts\python app.py
.\build.ps1
~~~

Для проверки интерфейса нужны Playwright и Chrome. Выполни `python tests/browser.py --exe` после сборки. Тест использует отдельный каталог данных. Лицензии зависимостей приведены в [THIRD_PARTY.txt](THIRD_PARTY.txt).

---

## Zawet AI for Windows

[Installer](https://github.com/YTOUY/zawet-ai/releases/latest/download/ZawetAI-Setup.exe) · [Portable executable](https://github.com/YTOUY/zawet-ai/releases/latest/download/ZawetAI.exe) · [Help](https://t.me/zawet_ai/10) · [Updates](https://t.me/zawetqq)

Search skills.sh, inspect a GitHub revision and review files before installing a skill for Codex, Claude Code or Cursor. The Windows x64 build is unsigned. The interface is in Russian. Git is required for skill downloads. Skill listings are not endorsements. Read instructions and scripts before trusting a project.

Compare responses from OpenAI, Claude, Gemini, DeepSeek, OpenRouter and Ollama with your own credentials. Set prices manually to estimate costs. The loopback API supports non-streaming text requests at GET /v1/models and POST /v1/chat/completions. Copy its address and bearer key from the model settings.

The app also includes a weekly GitHub feed, Codex MCP configuration, Markdown context export, screenshot palettes, silent MP4 slideshows via FFmpeg and SFTP uploads of static files. Telegram requests need a dedicated bot and local approval. Codex runs read-only. Files, chat history and previews stay in local storage unless you explicitly send them to a service. API keys use Windows DPAPI. Chat history is stored in plain SQLite.

Built with Python and a local web interface. Follow the PowerShell commands above to build from source. [Report an issue](https://github.com/YTOUY/zawet-ai/issues) or [discuss a feature](https://t.me/zawet_ai/6).
