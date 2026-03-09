from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.utils.keyboard import InlineKeyboardBuilder
from texts import BTN_REF, BTN_PROGRESS, BTN_DISCOUNT, BTN_FREE, BTN_ID, BTN_VISIT, BTN_USE_DISCOUNT


def main_keyboard():
    kb = ReplyKeyboardBuilder()
    kb.button(text=BTN_REF)
    kb.button(text=BTN_PROGRESS)
    kb.button(text=BTN_DISCOUNT)
    kb.button(text=BTN_USE_DISCOUNT)
    kb.button(text=BTN_FREE)
    kb.button(text=BTN_ID)
    kb.button(text=BTN_VISIT)
    kb.adjust(2, 2, 2, 1)
    return kb.as_markup(resize_keyboard=True)


def admin_visit_keyboard(visit_id):
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Подтвердить", callback_data=f"approve_visit:{visit_id}")
    kb.button(text="❌ Отклонить", callback_data=f"reject_visit:{visit_id}")
    kb.adjust(1)
    return kb.as_markup()