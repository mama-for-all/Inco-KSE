from aiogram.fsm.state import State, StatesGroup

class PostState(StatesGroup):
    waiting_for_captcha = State()
    waiting_for_content = State()