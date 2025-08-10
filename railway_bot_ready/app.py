
import asyncio
import logging
from tempfile import NamedTemporaryFile
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage

from gpt import call_gpt, transcribe_audio

# === Config: embedded token (as requested) ===
TELEGRAM_TOKEN = "8377982156:AAFPAx2X5tbeXxtsZ4oxS7Y8uE9o6-e6G9g"
# ============================================

logging.basicConfig(level=logging.INFO)

main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✅ Чек-ин сегодня"), KeyboardButton(text="💨 Практики")],
        [KeyboardButton(text="🧠 Дневник мыслей"), KeyboardButton(text="📆 Программы")],
        [KeyboardButton(text="🆘 SOS"), KeyboardButton(text="📊 Отчёт")]
    ],
    resize_keyboard=True
)

dp = Dispatcher(storage=MemoryStorage())

@dp.message(CommandStart())
async def start(m: Message):
    await m.answer(
        "Привет! Я помогу снижать стресс и наводить порядок в голове. "
        "Выбирай действие в меню ниже 👇",
        reply_markup=main_kb
    )

@dp.message(F.text.in_({"✅ Чек-ин сегодня", "Чек-ин", "Чек-ин сегодня"}))
async def checkin(m: Message):
    await m.answer("По шкале 0–10 как ты сейчас?")

@dp.message(F.text.regexp(r"^(?:[0-9]|10)$"))
async def checkin_score(m: Message):
    await m.answer("Какая эмоция ближе всего? (тревога/усталость/злость/грусть/стресс/ок)")

@dp.message(F.text.in_({"💨 Практики", "Практики"}))
async def practices(m: Message):
    await m.answer("Выбери практику: дыхание 4-7-8, 5-4-3-2-1, релаксация…")

@dp.message(F.text.in_({"🆘 SOS", "SOS"}))
async def sos(m: Message):
    await m.answer("Паническая атака / Не могу уснуть / Перегорел(а). Напиши, что ближе — дам протокол на 3–5 шагов.")

@dp.message(F.voice)
async def handle_voice(m: Message):
    logging.info("voice: incoming from user_id=%s", m.from_user.id)
    tmp = NamedTemporaryFile(delete=False, suffix=".ogg")
    tmp_path = tmp.name
    await m.bot.download(m.voice.file_id, tmp)
    tmp.close()
    logging.info("voice: downloaded to %s", tmp_path)
    await m.answer("🎧 Секунду, распознаю голос…")

    try:
        text = await transcribe_audio(tmp_path)
        if not text or text.startswith("Ошибка"):
            await m.answer(text if text else "Не получилось распознать голос 😔 Попробуй ещё раз.")
            return
        logging.info("voice: transcribed: %s", (text[:120] + "…") if len(text) > 120 else text)
        reply = await call_gpt([{"role":"user","content": text}])
        await m.answer(f"🗣️ Распознал: «{text}»\n\n{reply}")
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass

@dp.message()
async def dialog(m: Message):
    reply = await call_gpt([{"role":"user","content": m.text or ""}])
    await m.answer(reply)

async def main():
    bot = Bot(TELEGRAM_TOKEN)
    logging.info("🤖 Bot is starting in polling…")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
