from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from states import PostState

router = Router()

@router.message(PostState.waiting_for_captcha)
async def process_captcha(message: types.Message, state: FSMContext):
    data = await state.get_data()
    correct_answer = data.get("captcha_answer")
    
    if message.text.strip() == correct_answer:
        await state.set_state(PostState.waiting_for_content)
        await message.answer("✅ Вірно. Пиши.")
    else:
        await state.clear()
        await message.answer("❌ Невірно.")
