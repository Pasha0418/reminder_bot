# main.py
import asyncio
from datetime import date, timedelta

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, Text
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Text as CbText

from db import create_pool, add_task, get_tasks, delete_task, delete_all_tasks

API_TOKEN = "8230058538:AAHBR7119AkOSZVfH5xEWVyQ0ebol9nO2e4"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# FSM state for adding
class AddTaskState(StatesGroup):
    waiting_for_text = State()

# Reply keyboard (panel at bottom)
def panel_keyboard():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Сегодняшние задачи"), KeyboardButton(text="Завтрашние задачи")],
            [KeyboardButton(text="Добавить задачу на сегодня"), KeyboardButton(text="Добавить задачу на завтра")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return kb

# Build inline delete keyboard for a list of tasks
def build_delete_inline(rows, which_day_key: str):
    """
    rows: list of records with ['id','task']
    which_day_key: 'today' or 'tomorrow' -> used in del_all callback
    """
    buttons = []
    for r in rows:
        tid = r['id']
        buttons.append([InlineKeyboardButton(text=f"Удалить {tid}", callback_data=f"del_{tid}")])
    # add delete-all button for that day
    buttons.append([InlineKeyboardButton(text=f"Удалить все ({which_day_key})", callback_data=f"del_all_{which_day_key}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# /start
@dp.message(Command("start"))
async def cmd_start(msg: types.Message):
    await msg.answer("Привет! Кнопки внизу. Выбирай:", reply_markup=panel_keyboard())

# Show today's tasks
@dp.message(Text(text=["Сегодняшние задачи"]))
async def show_today(msg: types.Message):
    user_id = msg.from_user.id
    day = date.today()
    rows = await get_tasks(user_id, day)
    if rows:
        text = "Задачи на сегодня:\n" + "\n".join(f"{r['id']}. {r['task']}" for r in rows)
        kb = build_delete_inline(rows, "today")
        await msg.answer(text, reply_markup=kb)
    else:
        await msg.answer("Сегодня задач нет.", reply_markup=panel_keyboard())

# Show tomorrow's tasks
@dp.message(Text(text=["Завтрашние задачи"]))
async def show_tomorrow(msg: types.Message):
    user_id = msg.from_user.id
    day = date.today() + timedelta(days=1)
    rows = await get_tasks(user_id, day)
    if rows:
        text = "Задачи на завтра:\n" + "\n".join(f"{r['id']}. {r['task']}" for r in rows)
        kb = build_delete_inline(rows, "tomorrow")
        await msg.answer(text, reply_markup=kb)
    else:
        await msg.answer("На завтра задач нет.", reply_markup=panel_keyboard())

# Start adding today
@dp.message(Text(text=["Добавить задачу на сегодня"]))
async def start_add_today(msg: types.Message, state: FSMContext):
    await state.update_data(task_date=date.today().isoformat())
    await state.set_state(AddTaskState.waiting_for_text)
    await msg.answer("Напиши текст задачи для сегодня:")

# Start adding tomorrow
@dp.message(Text(text=["Добавить задачу на завтра"]))
async def start_add_tomorrow(msg: types.Message, state: FSMContext):
    await state.update_data(task_date=(date.today() + timedelta(days=1)).isoformat())
    await state.set_state(AddTaskState.waiting_for_text)
    await msg.answer("Напиши текст задачи на завтра:")

# Save task (FSM)
@dp.message(AddTaskState.waiting_for_text)
async def save_task(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    iso = data.get("task_date")
    try:
        task_date = date.fromisoformat(iso)
    except Exception:
        task_date = date.today()
    text = msg.text.strip()
    if not text:
        await msg.answer("Пустой текст — задача не сохранена. Попробуй ещё раз.")
        return
    await add_task(msg.from_user.id, text, task_date)
    await msg.answer(f"Задача на {task_date.isoformat()} сохранена ✅", reply_markup=panel_keyboard())
    await state.clear()

# Handle inline delete callbacks (single and all)
@dp.callback_query(CbText(startswith="del_"))
async def handle_delete_callback(call: types.CallbackQuery):
    data = call.data  # e.g. "del_15" or "del_all_today"
    user_id = call.from_user.id

    # delete all for day
    if data.startswith("del_all_"):
        which = data.split("_", 2)[2]  # 'today' or 'tomorrow'
        day = date.today() if which == "today" else date.today() + timedelta(days=1)
        await delete_all_tasks(user_id, day)
        await call.message.answer(f"Все задачи на {day.isoformat()} удалены ✅", reply_markup=panel_keyboard())
        await call.answer()
        return

    # delete single
    try:
        _, tid_str = data.split("_", 1)
        tid = int(tid_str)
    except Exception:
        await call.answer("Ошибка удаления.", show_alert=True)
        return

    await delete_task(user_id, tid)
    await call.message.answer(f"Задача {tid} удалена ✅", reply_markup=panel_keyboard())
    await call.answer()

# Run
async def main():
    await create_pool()
    try:
        print("Бот запущен...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
