from aiogram import Dispatcher
from handlers import start, tz, visual, audit, deploy, knowledge, history, settings, admin


def register_all_routers(dp: Dispatcher) -> None:
    dp.include_router(start.router)
    dp.include_router(tz.router)
    dp.include_router(visual.router)
    dp.include_router(audit.router)
    dp.include_router(deploy.router)
    dp.include_router(knowledge.router)
    dp.include_router(history.router)
    dp.include_router(settings.router)
    dp.include_router(admin.router)
