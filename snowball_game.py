
```python
import json, os, random
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from aiogram.types import LabeledPrice

TOKEN = "9288083681:AAFqaGRKRvZx9erkBnAsWk-oYl19ZPmSZ64"
PROVIDER_TOKEN = "1877036958:TEST:1be72de34d173251b914bd3f8042a4b3dca22a9c"

bot = Bot(token=TOKEN)
dp = Dispatcher(bot)
players = {}

def load():
    global players
    if os.path.exists("players.json"):
        with open("players.json") as f:
            players = json.load(f)
    else:
        players = {}

def save():
    with open("players.json", "w") as f:
        json.dump(players, f)

def get_player(uid):
    if uid not in players:
        players[uid] = {"hp": 100, "shield": False, "level": 0, "chance_bonus": 0}
    return players[uid]

def kb():
    return types.InlineKeyboardMarkup(row_width=2).add(
        types.InlineKeyboardButton("🎯 Бросок", callback_data="throw"),
        types.InlineKeyboardButton("⛄ Щит", callback_data="build"),
        types.InlineKeyboardButton("🍦 Лечиться", callback_data="eat"),
        types.InlineKeyboardButton("❤️ HP", callback_data="hp"),
        types.InlineKeyboardButton("🏪 Магазин", callback_data="shop"))

@dp.message_handler(commands=["start", "play"])
async def start(msg: types.Message):
    get_player(msg.from_user.id)
    await msg.answer("❄️ Война снежков!", reply_markup=kb())

@dp.callback_query_handler(lambda c: c.data in ["throw","build","eat","hp","shop","buy_lvl","buy_chance"])
async def tap(call: types.CallbackQuery):
    uid = call.from_user.id
    p = get_player(uid)
    act = call.data
    if act == "shop":
        await call.message.answer("🏪 Баффы за звёзды:", reply_markup=types.InlineKeyboardMarkup().add(
            types.InlineKeyboardButton("⭐ +1 уровень — 99⭐", callback_data="buy_lvl"),
            types.InlineKeyboardButton("⭐ +5% шанс — 199⭐", callback_data="buy_chance")))
        await call.answer(); return
    if act in ("buy_lvl","buy_chance"):
        title, price = ("+1 уровень", 99) if act == "buy_lvl" else ("+5% шанс", 199)
        await bot.send_invoice(call.message.chat.id, title, "Бафф", payload=act,
            currency="XTR", prices=[LabeledPrice(title, price)], provider_token=PROVIDER_TOKEN)
        await call.answer(); return
    if act == "hp":
        await call.answer(f"HP: {p['hp']} | Щит: {'да' if p['shield'] else 'нет'} | Ур: {p['level']} | Шанс: +{p['chance_bonus']}%"); return
    if act == "build":
        if p["shield"]:
            await call.answer("Уже есть щит!", show_alert=True); return
        p["shield"] = True; save(); await call.answer("⛄ Щит готов!"); return
    if act == "eat":
        p["hp"] = min(100, p["hp"] + random.randint(10,20)); save(); await call.answer(f"🍦 HP: {p['hp']}"); return
    foes = [u for u in players if u != uid]
    if not foes:
        await call.answer("Нет противников!", show_alert=True); return
    foe_id = random.choice(foes); fp = get_player(foe_id)
    bonus = random.random() < (0.01 + fp.get("chance_bonus",0)/100)
    dmg = random.randint(10,25) + fp.get("level",0)*2 + (50 if bonus else 0)
    if fp["shield"]:
        fp["shield"] = False; save(); txt = "⛄ Удар отражён щитом!"
    else:
        fp["hp"] = max(0, fp["hp"] - dmg); save(); txt = f"🎯 Урон {dmg} → HP {fp['hp']}"
    if bonus: txt += "\n💥 ЖЁЛТЫЙ СНЕЖОК!"
    if fp["hp"] == 0:
        txt += "\n💀 Противник мёртв!"; del players[foe_id]; save()
    await call.message.answer(txt); await call.answer()

@dp.pre_checkout_query_handler()
async def pre_checkout(pcq: types.PreCheckoutQuery):
await bot.answer_pre_checkout_query(pcq.id, ok=True)

@dp.message_handler(content_types=types.ContentType.SUCCESSFUL_PAYMENT)
async def paid(msg: types.Message):
    p = get_player(msg.from_user.id)
    if msg.successful_payment.invoice_payload == "buy_lvl":
        p["level"] += 1
    else:
        p["chance_bonus"] += 5
    await bot.answer_pre_checkout_query(pcq.id, ok=True)
    save(); await msg.answer("✅ Бафф куплен!")

load()
executor.start_polling(dp)
```
