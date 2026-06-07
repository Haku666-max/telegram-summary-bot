import os
import requests
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from pypdf import PdfReader
from docx import Document

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OLLAMA_MODEL = "qwen2.5:7b"

user_modes = {}

MODES = {
    "short": "Сделай очень короткое резюме в 2-3 предложения.",
    "normal": """
Сделай краткое и понятное резюме текста на русском языке.

Формат:
1. Главная мысль
2. Ключевые пункты
3. Что важно запомнить
""",
    "bullets": "Сделай резюме только в виде коротких пунктов. Без вступления."
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_modes[update.effective_user.id] = "normal"
    await update.message.reply_text(
        "Привет! Пришли длинный текст или файл .txt/.pdf/.docx, а я сделаю резюме.\n\n"
        "Команды:\n"
        "/short — очень кратко\n"
        "/normal — обычное резюме\n"
        "/bullets — только пункты"
    )


async def set_short(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_modes[update.effective_user.id] = "short"
    await update.message.reply_text("Режим: очень краткое резюме.")


async def set_normal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_modes[update.effective_user.id] = "normal"
    await update.message.reply_text("Режим: обычное резюме.")


async def set_bullets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_modes[update.effective_user.id] = "bullets"
    await update.message.reply_text("Режим: резюме пунктами.")


def ask_ollama(text: str, mode: str) -> str:
    instruction = MODES.get(mode, MODES["normal"])

    text = text[:12000]

    prompt = f"""
Ты полезный Telegram-бот для суммаризации текста.

Инструкция:
{instruction}

Текст:
{text}
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        },
        timeout=180
    )

    response.raise_for_status()
    return response.json()["response"]


def extract_txt(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
        return file.read()


def extract_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    pages_text = []

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            pages_text.append(page_text)

    return "\n".join(pages_text)


def extract_docx(file_path: str) -> str:
    document = Document(file_path)
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def extract_text_from_file(file_path: str, file_name: str) -> str:
    lower_name = file_name.lower()

    if lower_name.endswith(".txt"):
        return extract_txt(file_path)

    if lower_name.endswith(".pdf"):
        return extract_pdf(file_path)

    if lower_name.endswith(".docx"):
        return extract_docx(file_path)

    raise ValueError("Поддерживаются только файлы .txt, .pdf и .docx")


async def summarize_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    mode = user_modes.get(user_id, "normal")

    if len(text) < 100:
        await update.message.reply_text("Пришли текст подлиннее, чтобы было что суммаризировать.")
        return

    await update.message.reply_text("Думаю...")

    try:
        result = ask_ollama(text, mode)
        await update.message.reply_text(result[:4000])
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")


async def summarize_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    document = update.message.document
    file_name = document.file_name or "file"
    user_id = update.effective_user.id
    mode = user_modes.get(user_id, "normal")

    if not file_name.lower().endswith((".txt", ".pdf", ".docx")):
        await update.message.reply_text("Я поддерживаю только файлы .txt, .pdf и .docx.")
        return

    await update.message.reply_text("Файл получил. Читаю...")

    try:
        os.makedirs("downloads", exist_ok=True)

        telegram_file = await document.get_file()
        file_path = os.path.join("downloads", file_name)

        await telegram_file.download_to_drive(file_path)

        text = extract_text_from_file(file_path, file_name)

        if len(text.strip()) < 100:
            await update.message.reply_text(
                "Не удалось извлечь достаточно текста. Возможно, PDF состоит из сканов/картинок."
            )
            return

        await update.message.reply_text("Текст извлечён. Делаю резюме...")

        result = ask_ollama(text, mode)
        await update.message.reply_text(result[:4000])

    except Exception as e:
        await update.message.reply_text(f"Ошибка при обработке файла: {e}")


def main():
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не найден в .env")

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("short", set_short))
    app.add_handler(CommandHandler("normal", set_normal))
    app.add_handler(CommandHandler("bullets", set_bullets))

    app.add_handler(MessageHandler(filters.Document.ALL, summarize_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, summarize_text))

    print("Bot is running with text and document support...")
    app.run_polling()


if __name__ == "__main__":
    main()