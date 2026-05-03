from aiogram.fsm.state import State, StatesGroup


class VisualStates(StatesGroup):
    waiting_prompt = State()
