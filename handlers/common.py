from aiogram import Router, types, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config import CHANNEL_ID
from states import PostState
from utils.captcha_gen import generate_captcha

router = Router()

def get_main_keyboard():
    kb = [
        [KeyboardButton(text="✍️ Написати")],
        [KeyboardButton(text="🔗 Канал")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True, is_persistent=True)

@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Вітаю. Повна анонімність.\n"
        "Тисни кнопку, щоб написати.",
        reply_markup=get_main_keyboard()
    )

@router.message(F.text == "🔗 Канал")
async def show_channel_link(message: types.Message, bot: Bot):
    try:
        chat = await bot.get_chat(CHANNEL_ID)
        
        link = f"https://t.me/{chat.username}" if chat.username else chat.invite_link
        
        if link:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔗 Відкрити канал", url=link)]
            ])
            
            text = "<b>Incognito KSE 📬</b>"
            await message.answer(text, reply_markup=kb, parse_mode="HTML")
        else:
            await message.answer("❌ Помилкa")
            
    except Exception as e:
        await message.answer(f"❌ Помилкa")

@router.message(F.text == "✍️ Написати")
async def start_writing(message: types.Message, state: FSMContext):
    problem, answer = generate_captcha()
    await state.update_data(captcha_answer=answer)
    await state.set_state(PostState.waiting_for_captcha)
    
    await message.answer(f"Перевірка: {problem}")
