from aiogram.fsm.state import State, StatesGroup


class AuditStates(StatesGroup):
    waiting_code = State()
