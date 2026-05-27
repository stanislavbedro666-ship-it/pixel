import asyncio
import json
import random
import time

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiohttp import ClientTimeout

from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

BOT_TOKEN = "8878651259:AAHmd5p58vALcPXuWEqX0sYRj9Ej46cgh8Y"

ADMIN_ID = 5678583740
CHAT_ID = -1002273901954
CHANNEL = "@dzo_life"

DATA_FILE = "data.json"

# ================= DATABASE =================

def load_db():

    try:

        with open(
            DATA_FILE,
            "r",
            encoding="utf-8"
        ) as f:

            return json.load(f)

    except:

        return {
            "users": {},
            "cases": {},
            "promo": {},
            "last_case": None
        }


def save_db():

    with open(
        DATA_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            db,
            f,
            indent=2,
            ensure_ascii=False
        )


db = load_db()

# ================= BLOCK PRIVATE =================

class BlockPrivateMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler,
        event,
        data
    ):

        if isinstance(event, Message):

            if event.chat.type == "private":
                return

        if isinstance(event, CallbackQuery):

            if event.message.chat.type == "private":
                return

        return await handler(
            event,
            data
        )

# ================= USERS =================

def user(uid, username=None):

    uid = str(uid)

    if uid not in db["users"]:

        db["users"][uid] = {
            "tokens": 0,
            "xp": 0,
            "level": 1,
            "last_farm": 0,
            "farm_cd": 0,
            "daily": "",
            "cases_opened": 0,
            "username": username or ""
        }

    else:

        if username:

            db["users"][uid]["username"] = (
                username.lower()
            )

    return db["users"][uid]


def xp_need(level):

    return int(
        1000 * (1.2 ** (level - 1))
    )


def get_rank(level):

    if level >= 100:
        return "👑 Легенда"

    elif level >= 50:
        return "🔥 Мастер"

    elif level >= 30:
        return "💎 Алмаз"

    elif level >= 20:
        return "🏆 Платина"

    elif level >= 15:
        return "🥇 Золото"

    elif level >= 10:
        return "🥈 Серебро"

    elif level >= 5:
        return "🥉 Бронза"

    return "🐣 Новичок"


def format_time(seconds):

    hours = int(seconds // 3600)

    minutes = int(
        (seconds % 3600) // 60
    )

    if hours:

        return f"{hours}ч {minutes}м"

    return f"{minutes}м"

# ================= BOT =================

bot = Bot(
    BOT_TOKEN,
    timeout=ClientTimeout(total=60)
)

dp = Dispatcher()

dp.message.middleware(
    BlockPrivateMiddleware()
)

dp.callback_query.middleware(
    BlockPrivateMiddleware()
)

# ================= HELPERS =================

def admin(uid):

    return uid == ADMIN_ID


async def check_sub(user_id):

    try:

        member = await bot.get_chat_member(
            CHANNEL,
            user_id
        )

        return member.status not in [
            "left",
            "kicked"
        ]

    except:

        return False


async def get_profile(uid):

    uid = str(uid)

    try:

        member = await bot.get_chat(
            int(uid)
        )

        if member.username:

            link = (
                f"https://t.me/"
                f"{member.username}"
            )

        else:

            link = (
                f"tg://user?id={uid}"
            )

        return (
            f"<a href='{link}'>"
            f"{member.full_name}"
            f"</a>"
        )

    except:

        return "Unknown"


async def find_user_by_username(
    username
):

    username = username.replace(
        "@",
        ""
    ).lower()

    for uid, data in db["users"].items():

        saved_username = data.get(
            "username",
            ""
        ).lower()

        if saved_username == username:

            return int(uid)

    return None

# ================= XP =================

def add_xp(u, xp, uid=None):

    old_level = u["level"]

    u["xp"] += xp

    while (
        u["xp"] >=
        xp_need(u["level"])
    ):

        u["xp"] -= xp_need(
            u["level"]
        )

        u["level"] += 1

    if (
        uid and
        u["level"] > old_level
    ):

        asyncio.create_task(
            level_up_message(
                uid,
                u["level"]
            )
        )


async def level_up_message(
    uid,
    level
):

    try:

        profile = await get_profile(
            uid
        )

        await bot.send_message(
            CHAT_ID,
            f"🎉 Игрок {profile} "
            f"повысил уровень "
            f"до <b>{level}</b>!",
            parse_mode="HTML",
            disable_web_page_preview=True
        )

    except:
        pass

# ================= START =================

@dp.message(CommandStart())
async def start(msg: Message):

    if msg.chat.type == "private":
        return

    user(
        msg.from_user.id,
        msg.from_user.username
    )

    save_db()

# ================= BALANCE =================

@dp.message(F.text == "баланс")
async def balance(msg: Message):

    u = user(
        msg.from_user.id,
        msg.from_user.username
    )

    await msg.answer(
        f"💰 Баланс: "
        f"<b>{u['tokens']}</b> токенов",
        parse_mode="HTML"
    )

# ================= PROFILE =================

@dp.message(F.text == "профиль")
async def profile(msg: Message):

    u = user(
        msg.from_user.id,
        msg.from_user.username
    )

    need = xp_need(
        u["level"]
    )

    rank = get_rank(
        u["level"]
    )

    profile_link = await get_profile(
        msg.from_user.id
    )

    await msg.answer(
        f"👤 <b>ПРОФИЛЬ ИГРОКА</b>\n\n"
        f"🧷 Игрок: {profile_link}\n"
        f"🎖 Ранг: <b>{rank}</b>\n"
        f"💰 Токены: "
        f"<b>{u['tokens']}</b>\n"
        f"⭐ Уровень: "
        f"<b>{u['level']}</b>\n"
        f"📈 XP: "
        f"<b>{u['xp']}/{need}</b>\n"
        f"📦 Кейсов открыто: "
        f"<b>{u['cases_opened']}</b>",
        parse_mode="HTML",
        disable_web_page_preview=True
    )

# ================= TOKEN FARM =================

@dp.message(F.text == "токен")
async def farm(msg: Message):

    subscribed = await check_sub(
        msg.from_user.id
    )

    if not subscribed:

        return await msg.answer(
            f"❌ Подпишись "
            f"на канал {CHANNEL}"
        )

    u = user(
        msg.from_user.id,
        msg.from_user.username
    )

    now = time.time()

    if u["farm_cd"] == 0:

        u["farm_cd"] = random.randint(
            60,
            12000
        )

    remaining = (
        u["farm_cd"] -
        (
            now -
            u["last_farm"]
        )
    )

    if remaining > 0:

        return await msg.answer(
            f"⏳ Следующий "
            f"фарм через:\n"
            f"<b>{format_time(remaining)}</b>",
            parse_mode="HTML"
        )

    tokens = random.randint(
        1,
        1000
    )

    xp = random.randint(
        1,
        100
    )

    u["tokens"] += tokens

    add_xp(
        u,
        xp,
        msg.from_user.id
    )

    new_cd = random.randint(
        60,
        12000
    )

    u["last_farm"] = now
    u["farm_cd"] = new_cd

    save_db()

    await msg.answer(
        f"🎉 <b>ФАРМ УСПЕШЕН</b>\n\n"
        f"💰 Получено: "
        f"<b>{tokens}</b> токенов\n"
        f"⭐ Получено: "
        f"<b>{xp}</b> XP\n\n"
        f"⏳ Следующий "
        f"фарм через:\n"
        f"<b>{format_time(new_cd)}</b>",
        parse_mode="HTML"
    )

# ================= DAILY =================

@dp.message(F.text == "день")
async def daily(msg: Message):

    u = user(
        msg.from_user.id,
        msg.from_user.username
    )

    msk = ZoneInfo(
        "Europe/Moscow"
    )

    now = datetime.now(msk)

    today = now.strftime(
        "%Y-%m-%d"
    )

    if u["daily"] == today:

        tomorrow = (
            now.replace(
                hour=0,
                minute=0,
                second=0,
                microsecond=0
            ) + timedelta(days=1)
        )

        left = tomorrow - now

        hours = (
            left.seconds // 3600
        )

        minutes = (
            left.seconds % 3600
        ) // 60

        return await msg.answer(
            f"⏳ Следующая "
            f"награда через:\n"
            f"<b>{hours}ч "
            f"{minutes}м</b>",
            parse_mode="HTML"
        )

    reward = random.randint(
        1,
        2000
    )

    u["tokens"] += reward

    u["daily"] = today

    save_db()

    await msg.answer(
        f"🎁 <b>ЕЖЕДНЕВНАЯ "
        f"НАГРАДА</b>\n\n"
        f"💰 Получено: "
        f"<b>{reward}</b> токенов",
        parse_mode="HTML"
    )
    # ================= CASE SYSTEM =================

async def send_case():

    if db.get("last_case"):

        old_case = db["last_case"]

        if old_case in db["cases"]:

            db["cases"][old_case][
                "active"
            ] = False

    case_id = str(int(time.time()))

    db["last_case"] = case_id

    db["cases"][case_id] = {
        "active": True
    }

    kb = InlineKeyboardBuilder()

    kb.button(
        text="🎁 Забрать награду",
        callback_data=f"case:{case_id}"
    )

    try:

        await bot.send_message(
            CHAT_ID,
            "🎲 <b>ПОЯВИЛСЯ "
            "КЕЙС!</b>\n\n"
            "Успей забрать "
            "награду 🎉",
            parse_mode="HTML",
            reply_markup=kb.as_markup()
        )

    except Exception as e:

        print(
            "CASE ERROR:",
            e
        )

    save_db()


async def case_loop():

    msk = ZoneInfo(
        "Europe/Moscow"
    )

    while True:

        now = datetime.now(msk)

        hour = now.hour

        # 08:00 - 22:00
        # 1-40 минут
        if 8 <= hour < 22:

            wait_time = random.randint(
                60,
                2400
            )

        # 22:00 - 08:00
        # 40-80 минут
        else:

            wait_time = random.randint(
                2400,
                4800
            )

        print(
            f"NEXT CASE IN "
            f"{wait_time} SEC"
        )

        await asyncio.sleep(
            wait_time
        )

        await send_case()


@dp.message(F.text == "спавнкейс")
async def spawn_case(msg: Message):

    if not admin(
        msg.from_user.id
    ):
        return

    await send_case()


@dp.callback_query(
    F.data.startswith("case:")
)
async def take_case(
    call: CallbackQuery
):

    case_id = (
        call.data.split(":")[1]
    )

    if case_id not in db["cases"]:
        return

    if (
        case_id !=
        db.get("last_case")
    ):

        return await call.answer(
            "❌ Был заспавнен "
            "более свежий кейс",
            show_alert=True
        )

    if not db["cases"][case_id][
        "active"
    ]:

        return await call.answer(
            "❌ Уже забрали"
        )

    db["cases"][case_id][
        "active"
    ] = False

    u = user(
        call.from_user.id,
        call.from_user.username
    )

    tokens = random.randint(
        1,
        3000
    )

    xp = random.randint(
        1,
        300
    )

    u["tokens"] += tokens

    add_xp(
        u,
        xp,
        call.from_user.id
    )

    u["cases_opened"] += 1

    save_db()

    profile = await get_profile(
        call.from_user.id
    )

    now = datetime.now().strftime(
        "%H:%M"
    )

    await call.message.edit_text(
        f"🎁 <b>КЕЙС ОТКРЫТ</b>\n\n"
        f"👤 Забрал: {profile}\n"
        f"🕒 Время: "
        f"<b>{now}</b>\n\n"
        f"💰 +{tokens} токенов\n"
        f"⭐ +{xp} XP",
        parse_mode="HTML",
        disable_web_page_preview=True
    )

    await call.answer()

# ================= TOP =================

@dp.message(F.text == "топ")
async def top(msg: Message):

    top_tokens = sorted(
        db["users"].items(),
        key=lambda x: x[1]["tokens"],
        reverse=True
    )[:10]

    top_levels = sorted(
        db["users"].items(),
        key=lambda x: x[1]["level"],
        reverse=True
    )[:10]

    medals = [
        "🥇",
        "🥈",
        "🥉"
    ]

    total_tokens = sum(
        x["tokens"]
        for x in db["users"].values()
    )

    text = (
        "🏆 <b>ТОП ИГРОКОВ</b>\n\n"
    )

    text += (
        "💰 <b>ТОП ПО ТОКЕНАМ</b>\n\n"
    )

    for i, (
        uid,
        u
    ) in enumerate(
        top_tokens,
        1
    ):

        name = await get_profile(
            uid
        )

        icon = (
            medals[i - 1]
            if i <= 3
            else "🔹"
        )

        text += (
            f"{icon} {name} — "
            f"<b>{u['tokens']}</b>\n"
        )

    text += (
        "\n🏅 <b>ТОП "
        "ПО УРОВНЮ</b>\n\n"
    )

    for i, (
        uid,
        u
    ) in enumerate(
        top_levels,
        1
    ):

        name = await get_profile(
            uid
        )

        rank = get_rank(
            u["level"]
        )

        icon = (
            medals[i - 1]
            if i <= 3
            else "🔹"
        )

        text += (
            f"{icon} {name} — "
            f"<b>{u['level']}</b> "
            f"lvl ({rank})\n"
        )

    text += (
        "\n📊 <b>ОБЩАЯ "
        "СТАТИСТИКА</b>\n\n"
        f"👥 Игроков: "
        f"<b>{len(db['users'])}</b>\n"
        f"💰 Всего токенов: "
        f"<b>{total_tokens}</b>"
    )

    await msg.answer(
        text,
        parse_mode="HTML",
        disable_web_page_preview=True
    )

# ================= PROMO =================

@dp.message(
    F.text.startswith("промо ")
)
async def promo(msg: Message):

    code = msg.text.split(
        " ",
        1
    )[1]

    if code not in db["promo"]:

        return await msg.answer(
            "❌ Промокод "
            "не найден"
        )

    promo_data = db["promo"][code]

    reward = promo_data["reward"]

    u = user(
        msg.from_user.id,
        msg.from_user.username
    )

    u["tokens"] += reward

    promo_data["uses"] -= 1

    left = promo_data["uses"]

    if promo_data["uses"] <= 0:

        del db["promo"][code]

    save_db()

    await msg.answer(
        f"🎁 <b>ПРОМОКОД "
        f"АКТИВИРОВАН</b>\n\n"
        f"💰 Получено: "
        f"<b>{reward}</b> токенов\n"
        f"👥 Осталось "
        f"активаций: "
        f"<b>{left}</b>",
        parse_mode="HTML"
    )
    # ================= ADMIN =================

@dp.message(
    F.text.startswith("выдать ")
)
async def give(msg: Message):

    if not admin(
        msg.from_user.id
    ):
        return

    try:

        parts = msg.text.split()

        if len(parts) < 2:

            return await msg.answer(
                "❌ Использование:\n"
                "выдать сумма "
                "@username\n"
                "или\n"
                "выдать сумма id"
            )

        amount = int(parts[1])

        # ================= REPLY =================

        if msg.reply_to_message:

            target_id = (
                msg.reply_to_message
                .from_user.id
            )

        else:

            if len(parts) < 3:

                return await msg.answer(
                    "❌ Укажи "
                    "пользователя"
                )

            target = parts[2]

            # ================= USERNAME =================

            if target.startswith("@"):

                target_id = (
                    await find_user_by_username(
                        target
                    )
                )

                if not target_id:

                    return await msg.answer(
                        "❌ Username "
                        "не найден"
                    )

            # ================= ID =================

            else:

                try:

                    target_id = int(
                        target
                    )

                except:

                    return await msg.answer(
                        "❌ Неверный ID"
                    )

        # ================= USER =================

        u = user(target_id)

        u["tokens"] += amount

        save_db()

        profile = await get_profile(
            target_id
        )

        await msg.answer(
            f"✅ {profile} "
            f"получил "
            f"<b>{amount}</b> "
            f"токенов",
            parse_mode="HTML",
            disable_web_page_preview=True
        )

    except Exception as e:

        print(
            "GIVE ERROR:",
            e
        )

        await msg.answer(
            "❌ Ошибка"
        )


@dp.message(
    F.text.startswith("забрать ")
)
async def take(msg: Message):

    if not admin(
        msg.from_user.id
    ):
        return

    try:

        parts = msg.text.split()

        if len(parts) < 2:

            return await msg.answer(
                "❌ Использование:\n"
                "забрать сумма "
                "@username\n"
                "или\n"
                "забрать сумма id"
            )

        amount = int(parts[1])

        # ================= REPLY =================

        if msg.reply_to_message:

            target_id = (
                msg.reply_to_message
                .from_user.id
            )

        else:

            if len(parts) < 3:

                return await msg.answer(
                    "❌ Укажи "
                    "пользователя"
                )

            target = parts[2]

            # ================= USERNAME =================

            if target.startswith("@"):

                target_id = (
                    await find_user_by_username(
                        target
                    )
                )

                if not target_id:

                    return await msg.answer(
                        "❌ Username "
                        "не найден"
                    )

            # ================= ID =================

            else:

                try:

                    target_id = int(
                        target
                    )

                except:

                    return await msg.answer(
                        "❌ Неверный ID"
                    )

        # ================= USER =================

        u = user(target_id)

        u["tokens"] = max(
            0,
            u["tokens"] - amount
        )

        save_db()

        profile = await get_profile(
            target_id
        )

        await msg.answer(
            f"✅ У {profile} "
            f"забрано "
            f"<b>{amount}</b> "
            f"токенов",
            parse_mode="HTML",
            disable_web_page_preview=True
        )

    except Exception as e:

        print(
            "TAKE ERROR:",
            e
        )

        await msg.answer(
            "❌ Ошибка"
        )


@dp.message(
    F.text.startswith(
        "создатьпромо "
    )
)
async def create_promo(
    msg: Message
):

    if not admin(
        msg.from_user.id
    ):
        return

    try:

        _, code, amount, uses = (
            msg.text.split()
        )

        db["promo"][code] = {
            "reward": int(amount),
            "uses": int(uses)
        }

        save_db()

        await msg.answer(
            f"✅ Промокод "
            f"создан\n\n"
            f"🎁 Награда: "
            f"{amount}\n"
            f"👥 Лимит "
            f"активаций: "
            f"{uses}"
        )

    except Exception as e:

        print(
            "PROMO ERROR:",
            e
        )

        await msg.answer(
            "❌ Ошибка"
        )
# ================= AUTO SAVE USERS =================

@dp.message()
async def save_all_users(msg: Message):

    user(
        msg.from_user.id,
        msg.from_user.username
    )

    save_db()
# ================= MAIN =================

async def main():

    asyncio.create_task(
        case_loop()
    )

    print("BOT STARTED")

    while True:

        try:

            await dp.start_polling(
                bot
            )

        except Exception as e:

            print(
                "POLLING ERROR:",
                e
            )

            await asyncio.sleep(5)


if __name__ == "__main__":

    asyncio.run(main())