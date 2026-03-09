import asyncio
import logging

from aiogram import Bot, Dispatcher, Router, F, types
from aiogram.filters import Command
from aiogram.types import CallbackQuery

import config as cfg
from db import Database
import markups as nav
from texts import (
    BTN_REF, BTN_PROGRESS, BTN_DISCOUNT, BTN_FREE, BTN_ID, BTN_VISIT,
    WELCOME_TEXT, BTN_USE_DISCOUNT
)

logging.basicConfig(level=logging.INFO)

bot = Bot(token=cfg.TOKEN)
dp = Dispatcher()
router = Router()
db = Database(cfg.DB_FILE)

@router.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    parts = message.text.split(maxsplit=1)
    referrer_id = None

    if len(parts) > 1:
        raw_ref = parts[1].strip()
        if raw_ref.isdigit():
            referrer_id = int(raw_ref)

    if not db.user_exists(user_id):
        if referrer_id and referrer_id != user_id:
            db.add_user(user_id, referrer_id)
            await message.answer(
                f"{WELCOME_TEXT}\n\n"
                f"Ты зарегистрировалась по приглашению 🌸\n"
                f"После подтверждённого визита тебе будет начислена скидка {cfg.REFERRAL_BONUS} ₽.",
                reply_markup=nav.main_keyboard()
            )
            return
        else:
            db.add_user(user_id)

    await message.answer(WELCOME_TEXT, reply_markup=nav.main_keyboard())


@router.message(F.text == BTN_REF)
async def show_ref_link(message: types.Message):
    user_id = message.from_user.id
    registered = db.count_registered_referrals(user_id)
    confirmed = db.count_confirmed_referrals(user_id)

    await message.answer(
        f"Твоя ссылка:\n"
        f"https://t.me/{cfg.BOT_NICKNAME}?start={user_id}\n\n"
        f"Зарегистрировались по ссылке: {registered}\n"
        f"Подтверждённых подруг: {confirmed}"
    )


@router.message(F.text == BTN_PROGRESS)
async def show_progress(message: types.Message):
    user_id = message.from_user.id
    confirmed = db.count_confirmed_referrals(user_id)
    left = max(cfg.FREE_VISIT_TARGET - confirmed, 0)

    await message.answer(
        f"Подтверждённых подруг: {confirmed}\n"
        f"До бесплатного маникюра осталось: {left}"
    )


@router.message(F.text == BTN_DISCOUNT)
async def show_discount(message: types.Message):
    user_id = message.from_user.id
    balance = db.get_discount_balance(user_id)

    await message.answer(f"Твоя накопленная скидка: {balance} ₽")

@router.message(F.text == BTN_USE_DISCOUNT)
async def use_discount(message: types.Message):
    user_id = message.from_user.id
    balance = db.get_discount_balance(user_id)
    if(balance <= 0):
        await message.answer("У тебя пока нет скидки")
    else:
        db.spend_discount(user_id, balance)
        await message.answer(f"Применена скидка {balance} ₽")


@router.message(F.text == BTN_FREE)
async def show_free_visit(message: types.Message):
    user_id = message.from_user.id
    if db.has_free_visit(user_id):
        db.spend_free_visit(user_id)
        await message.answer("Поздравляем! Следующий маникюр бесплатно🎉")
    else:
        confirmed = db.count_confirmed_referrals(user_id)
        left = max(cfg.FREE_VISIT_TARGET - confirmed, 0)
        await message.answer(
            f"Бесплатного маникюра пока нет.\n"
            f"Нужно ещё подтверждённых подруг: {left}"
        )


@router.message(F.text == BTN_ID)
async def show_my_id(message: types.Message):
    await message.answer(f"Твой ID: {message.from_user.id}")


@router.message(F.text == BTN_VISIT)
async def request_visit(message: types.Message):
    user_id = message.from_user.id
    if not db.user_exists(user_id):
        await message.answer("Сначала нажми /start")
        return
    if db.has_active_visit_request(user_id):
        await message.answer("Заявка уже отправлена администратору ⏳")
        return

    db.create_visit_request(user_id)
    visit_id = db.get_last_requested_visit_id(user_id)

    await message.answer("Заявка на визит отправлена администратору ✅")

    try:
        await bot.send_message(
            cfg.ADMIN_ID,
            f"Новая заявка на визит\n\n"
            f"Пользователь: {message.from_user.full_name}\n"
            f"ID: {user_id}",
            reply_markup=nav.admin_visit_keyboard(visit_id)
        )
    except Exception as e:
        print("Ошибка отправки админу:", e)

@router.callback_query(F.data.startswith("approve_visit:"))
async def approve_visit_callback(callback: types.CallbackQuery):
    print("callback data:", callback.data)

    if callback.from_user.id != cfg.ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return

    visit_id = int(callback.data.split(":")[1])
    print("visit_id:", visit_id)

    visit = db.get_visit(visit_id)
    print("visit from db:", visit)

    if not visit:
        await callback.answer("Визит не найден", show_alert=True)
        return

    _, user_id, status, *_ = visit
    print("user_id:", user_id, "status:", status)

    if status != "requested":
        await callback.answer("Заявка уже обработана")
        return

    db.approve_visit(visit_id, callback.from_user.id)

    referrer_id = db.get_referrer_id(user_id)
    print("referrer_id:", referrer_id)

    if not referrer_id:
        await callback.message.edit_text(
            callback.message.text + "\n\n✅ Визит подтверждён\n⚠️ Реферер не найден, бонус не начислен"
        )
        await callback.answer("Подтверждено без бонуса")
        return

    if referrer_id:
        reward_type = "visit_bonus_500"
        print("reward exists:", db.reward_exists(referrer_id, user_id, reward_type))

        if not db.reward_exists(referrer_id, user_id, reward_type):
            print("начисляем бонусы")
            db.add_discount(user_id, cfg.REFERRAL_BONUS)
            db.add_discount(referrer_id, cfg.REFERRAL_BONUS)
            db.add_reward(referrer_id, user_id, reward_type, cfg.REFERRAL_BONUS)

            confirmed = db.count_confirmed_referrals(referrer_id)
            print("confirmed referrals:", confirmed)

            if confirmed >= cfg.FREE_VISIT_TARGET and not db.has_free_visit(referrer_id):
                db.grant_free_visit(referrer_id)
                await bot.send_message(
                    referrer_id,
                    "Поздравляем! У тебя появился бесплатный маникюр 🎉"
                )

            await bot.send_message(user_id, f"Тебе начислена скидка {cfg.REFERRAL_BONUS} ₽")
            await bot.send_message(referrer_id, f"Тебе начислена скидка {cfg.REFERRAL_BONUS} ₽")

    await callback.message.edit_text(callback.message.text + "\n\n✅ Визит подтверждён")
    await callback.answer("Подтверждено")


@router.callback_query(F.data.startswith("reject_visit:"))
async def reject_visit_callback(callback: CallbackQuery):
    if callback.from_user.id != cfg.ADMIN_ID:
        await callback.answer("Нет доступа", show_alert=True)
        return

    visit_id = int(callback.data.split(":")[1])
    visit = db.get_visit(visit_id)

    if not visit:
        await callback.answer("Визит не найден", show_alert=True)
        return

    _, user_id, status, *_ = visit

    if status != "requested":
        await callback.answer("Заявка уже обработана")
        return

    db.reject_visit(visit_id, callback.from_user.id)

    await bot.send_message(
        user_id,
        "Администратор отклонил заявку на визит."
    )

    await callback.message.edit_text(
        callback.message.text + "\n\n❌ Визит отклонён"
    )
    await callback.answer("Отклонено")



async def main():
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Starting polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
