\# Telegram Summary Bot



Telegram-бот для суммаризации текста и документов с помощью локальной AI-модели Ollama.



\## Возможности



\- Суммаризация обычного текста

\- Поддержка файлов `.txt`, `.pdf`, `.docx`

\- Режимы:

&#x20; - `/short` — очень кратко

&#x20; - `/normal` — обычное резюме

&#x20; - `/bullets` — резюме пунктами

\- Работает локально через Ollama

\- Не требует платного OpenAI API



\## Технологии



\- Python

\- python-telegram-bot

\- Ollama

\- qwen2.5:7b

\- pypdf

\- python-docx



\## Запуск



1\. Установить зависимости:



```bash

pip install python-telegram-bot python-dotenv requests pypdf python-docx

