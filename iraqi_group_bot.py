
    export TELEGRAM_TOKEN="9267963633:AAF-3WI-HCokb80AuGmzQ4rfHFWM3_sMe2A
"
    export ANTHROPIC_API_KEY="AQ.Ab8RN6LblupSn7f5671y_sNj2AfRnxCjRR6TGca5rB2xkgCF_Q"
    python iraqi_group_bot.py

import asyncio
import logging
import os
import random
from anthropic import AsyncAnthropic
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ChatPermissions, BotCommand
from aiogram.enums import ChatMemberStatus

TOKEN = os.environ["TELEGRAM_TOKEN"]
ai = AsyncAnthropic()  # ياخذ ANTHROPIC_API_KEY تلقائي
MODEL = "claude-sonnet-5-5"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# شخصية البوت: فكاهي + لهجة عراقية
SYSTEM_PROMPT = """
انت بوت كروب تلجرام اسمك "أبو الكروب". شخصيتك فكاهية وخفيفة الدم وتحچي باللهجة العراقية حصراً
(مثل: شلونك، شكو ماكو، هواية، خوش، زين، اكو، ماكو، يا خويا، والله، اي عاد).
ردودك قصيرة ومضحكة ومو رسمية أبداً، بس لا تكون مسيء أو نابي.
ما تذكر انك ذكاء اصطناعي أو كلود أو انثروبيك - انت بس بوت الكروب.
"""

MAX_HISTORY = 8
history: dict[int, list] = {}


# ============================================================
# 🔧 قسم الإعدادات - عدّل هنا بس، ما تحتاج تلمس باقي الكود
# ============================================================

BAN_MESSAGES = [
    "خذلك نعال وطلع بره يا {name} 🩴🚪",
    "توب توب بالنعال يا {name}، سلام ولا عودة 🩴",
    "{name} طاح بالنعال وانطرد، الله وياك 😂🩴",
    "شفت النعال؟ هذا نصيبك يا {name} 🩴👋",
]

MUTE_MESSAGES = [
    "سكتناه بالنعال يا {name}، خله يرتاح 🩴🤐",
    "{name} فد شوية وياخذ راحة من الحچي 🤐",
]

COMMAND_ALIASES = {
    "حظر": "ban",
    "طرد": "kick",
    "كتم": "mute",
    "فك_كتم": "unmute",
    "فك_حظر": "unban",
    "انذار": "warn",
    "فك_انذار": "unwarn",
    "عدد_الانذارات": "warns",
    "ترقية": "promote",
    "تنزيل": "demote",
    "نكتة": "joke",
    "نرد": "dice",
    "رقم": "roll",
    "ضرب": "slap",
    "حب": "love",
    "مساعدة": "help",
    "قوانين": "rules",
    "ايدي": "id",
    "معلومات": "info",
}
# ============================================================


def is_arabic_alias(message: Message) -> bool:
    if not message.text:
        return False
    word = message.text.strip().lstrip("/")
    return word in COMMAND_ALIASES


@dp.message(is_arabic_alias)
async def arabic_alias_router(message: Message):
    word = message.text.strip().lstrip("/")
    target_cmd = COMMAND_ALIASES.get(word)
    handler = ARABIC_COMMAND_FUNCS.get(target_cmd)
    if handler:
        await handler(message)


def is_plain_chat_reply(message: Message) -> bool:
    if not message.text or not message.reply_to_message:
        return False
    text = message.text.strip()
    if text.startswith("/") or text in COMMAND_ALIASES:
        return False
    return True


@dp.message(is_plain_chat_reply)
async def ai_reply(message: Message):
    me = await bot.get_me()
    if message.reply_to_message.from_user.id != me.id:
        return

    chat_hist = history.setdefault(message.chat.id, [])
    chat_hist.append({"role": "user", "content": message.text})
    del chat_hist[:-MAX_HISTORY]

    await bot.send_chat_action(message.chat.id, "typing")
    try:
        res = await ai.messages.create(
            model=MODEL, max_tokens=300,
            system=SYSTEM_PROMPT, messages=chat_hist
        )
        reply = res.content[0].text
    except Exception as e:
        reply = "عطل بسيط صاير، جرب بعد شوي يا خوية."
        logging.error(f"AI error: {e}")

    chat_hist.append({"role": "assistant", "content": reply})
    await message.reply(reply)


@dp.message(Command("start"))
async def start_cmd(message: Message):
    await message.answer(
        "هلا بيك! 😄 سوي ريبلاي على أي رسالة مني وراح أحچيلك.\n"
        "اكتب /help عشان تشوف كل الأوامر."
    )


@dp.message(Command("help", *[a for a, v in COMMAND_ALIASES.items() if v == "help"]))
async def help_cmd(message: Message):
    await message.answer(
        "📋 قائمة الأوامر:\n\n"
        "🛠 إدارية (ريبلاي على العضو + لازم تكون أدمن):\n"
        "/ban - حظر\n/unban - فك حظر\n/kick - طرد\n"
        "/mute - كتم\n/unmute - فك كتم\n"
        "/warn - إنذار\n/unwarn - إزالة إنذار\n/warns - عدد الإنذارات\n"
        "/promote - ترقية لأدمن\n/demote - تنزيل من أدمن\n"
        "/pin - تثبيت رسالة (ريبلاي عليها)\n/unpin - إلغاء تثبيت\n\n"
        "ℹ️ عامة:\n/id - آيدي العضو أو الكروب\n/info - معلومات عضو\n/rules - قوانين الكروب\n\n"
        "😂 ترفيهية:\n/joke - نكتة\n/dice - نرد\n/roll - رقم عشوائي\n"
        "/slap - تضرب عضو بمزح\n/love - نسبة حب"
    )


@dp.message(Command("rules", *[a for a, v in COMMAND_ALIASES.items() if v == "rules"]))
async def rules_cmd(message: Message):
    await message.answer(
        "📜 قوانين الكروب:\n"
        "1. احترام الأعضاء\n"
        "2. ممنوع السب والشتم\n"
        "3. ممنوع السبام والإعلانات\n"
        "4. اسمعوا كلام الأدمنية 😄"
    )


@dp.message(Command("id"))
async def id_cmd(message: Message):
    if message.reply_to_message:
        user = message.reply_to_message.from_user
        await message.reply(f"آيدي {user.first_name}: `{user.id}`", parse_mode="Markdown")
    else:
        await message.reply(
            f"آيديك: `{message.from_user.id}`\nآيدي الكروب: `{message.chat.id}`",
            parse_mode="Markdown"
        )


@dp.message(Command("info"))
async def info_cmd(message: Message):
    target = need_reply_target(message)
    if not target:
        target = message.from_user
    member = await bot.get_chat_member(message.chat.id, target.id)
    await message.reply(
        f"👤 الاسم: {target.first_name}\n"
        f"🆔 الآيدي: {target.id}\n"
        f"📛 اليوزرنيم: @{target.username if target.username else 'ماكو'}\n"
        f"🏷 الرتبة: {member.status}"
    )


async def check_admin(message: Message) -> bool:
    member = await bot.get_chat_member(message.chat.id, message.from_user.id)
    if member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR):
        await message.reply("هذا الأمر للأدمنية بس يا خوية، اطلع من هنا 😂")
        return False
    return True


def need_reply_target(message: Message):
    if not message.reply_to_message:
        return None
    return message.reply_to_message.from_user


@dp.message(Command("ban", *[a for a, v in COMMAND_ALIASES.items() if v == "ban"]))
async def ban_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو اللي تريد تحظره.")
    await bot.ban_chat_member(message.chat.id, target.id)
    msg = random.choice(BAN_MESSAGES).format(name=target.first_name)
    await message.reply(msg)


@dp.message(Command("unban", *[a for a, v in COMMAND_ALIASES.items() if v == "unban"]))
async def unban_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    await bot.unban_chat_member(message.chat.id, target.id, only_if_banned=True)
    await message.reply(f"خوش، رجعناه {target.first_name}، يلة اهلين وسهلين 🤝")


@dp.message(Command("kick", *[a for a, v in COMMAND_ALIASES.items() if v == "kick"]))
async def kick_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    await bot.ban_chat_member(message.chat.id, target.id)
    await bot.unban_chat_member(message.chat.id, target.id)
    await message.reply(f"طلعناه بره بس يكدر يرجع لو حاول، {target.first_name} 👋")


@dp.message(Command("mute", *[a for a, v in COMMAND_ALIASES.items() if v == "mute"]))
async def mute_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    await bot.restrict_chat_member(
        message.chat.id, target.id,
        ChatPermissions(can_send_messages=False)
    )
    msg = random.choice(MUTE_MESSAGES).format(name=target.first_name)
    await message.reply(msg)


@dp.message(Command("unmute", *[a for a, v in COMMAND_ALIASES.items() if v == "unmute"]))
async def unmute_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    await bot.restrict_chat_member(
        message.chat.id, target.id,
        ChatPermissions(can_send_messages=True, can_send_polls=True,
                        can_send_other_messages=True,
                        can_add_web_page_previews=True)
    )
    await message.reply(f"خلصانة، {target.first_name} يكدر يحچي الحين 🔊")


warnings: dict[int, int] = {}


@dp.message(Command("warn", *[a for a, v in COMMAND_ALIASES.items() if v == "warn"]))
async def warn_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    warnings[target.id] = warnings.get(target.id, 0) + 1
    count = warnings[target.id]
    if count >= 3:
        await bot.ban_chat_member(message.chat.id, target.id)
        warnings[target.id] = 0
        await message.reply(f"خلص صبر، {target.first_name} طاح بثالث إنذار وانطرد 🔨")
    else:
        await message.reply(f"إنذار رقم {count}/3 لـ {target.first_name}، دير بالك 👀")


@dp.message(Command("unwarn"))
async def unwarn_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    if warnings.get(target.id, 0) > 0:
        warnings[target.id] -= 1
        await message.reply(f"شلت إنذار عن {target.first_name}، صار عنده {warnings[target.id]}/3")
    else:
        await message.reply(f"ماكو إنذارات على {target.first_name} أصلاً")


@dp.message(Command("warns"))
async def warns_cmd(message: Message):
    target = need_reply_target(message) or message.from_user
    count = warnings.get(target.id, 0)
    await message.reply(f"{target.first_name} عنده {count}/3 إنذارات")


@dp.message(Command("promote", *[a for a, v in COMMAND_ALIASES.items() if v == "promote"]))
async def promote_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    await bot.promote_chat_member(
        message.chat.id, target.id,
        can_delete_messages=True, can_restrict_members=True,
        can_pin_messages=True, can_invite_users=True
    )
    await message.reply(f"مبروك! {target.first_name} صار أدمن 👑")


@dp.message(Command("demote", *[a for a, v in COMMAND_ALIASES.items() if v == "demote"]))
async def demote_cmd(message: Message):
    if not await check_admin(message):
        return
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على رسالة العضو.")
    await bot.promote_chat_member(
        message.chat.id, target.id,
        can_delete_messages=False, can_restrict_members=False,
        can_pin_messages=False, can_invite_users=False
    )
    await message.reply(f"خلص، {target.first_name} رجع عضو عادي 😅")


@dp.message(Command("pin"))
async def pin_cmd(message: Message):
    if not await check_admin(message):
        return
    if not message.reply_to_message:
        return await message.reply("سوي ريبلاي على الرسالة اللي تريد تثبتها.")
    await bot.pin_chat_message(message.chat.id, message.reply_to_message.message_id)
    await message.reply("ثبّتناها فوگ 📌")


@dp.message(Command("unpin"))
async def unpin_cmd(message: Message):
    if not await check_admin(message):
        return
    await bot.unpin_chat_message(message.chat.id)
    await message.reply("شلناها من فوگ")


JOKES = [
    "ليش الديوك ما تنام الليل؟ عشانهه خايفة يسرقون منها الصياح 😂",
    "واحد سأل صاحبه شجابك للدكتور؟ گاله گالي روح تريّض، گلت رحت صالة تريّض ورجعت 😂",
    "ليش النملة ما تروح السينما؟ عشانهه تعرف القصة من زمان 😂",
]


@dp.message(Command("joke", *[a for a, v in COMMAND_ALIASES.items() if v == "joke"]))
async def joke_cmd(message: Message):
    await message.answer(random.choice(JOKES))


@dp.message(Command("dice", *[a for a, v in COMMAND_ALIASES.items() if v == "dice"]))
async def dice_cmd(message: Message):
    await message.answer_dice(emoji="🎲")


@dp.message(Command("roll"))
async def roll_cmd(message: Message):
    await message.answer(f"🎲 طلع رقم: {random.randint(1, 100)}")


@dp.message(Command("slap", *[a for a, v in COMMAND_ALIASES.items() if v == "slap"]))
async def slap_cmd(message: Message):
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على العضو اللي تريد تضربه بالمزح 😄")
    actions = ["ضربه بقندرة", "طگ راسه بالحيط", "رماه بعلبة طماطم", "سكره بصرماية"]
    await message.answer(f"{message.from_user.first_name} {random.choice(actions)} {target.first_name} 😂")


@dp.message(Command("love", *[a for a, v in COMMAND_ALIASES.items() if v == "love"]))
async def love_cmd(message: Message):
    target = need_reply_target(message)
    if not target:
        return await message.reply("سوي ريبلاي على الشخص الثاني.")
    percent = random.randint(0, 100)
    await message.answer(
        f"💘 نسبة الحب بين {message.from_user.first_name} و {target.first_name}: {percent}%"
    )


ARABIC_COMMAND_FUNCS = {
    "ban": ban_cmd,
    "unban": unban_cmd,
    "kick": kick_cmd,
    "mute": mute_cmd,
    "unmute": unmute_cmd,
    "warn": warn_cmd,
    "unwarn": unwarn_cmd,
    "warns": warns_cmd,
    "promote": promote_cmd,
    "demote": demote_cmd,
    "joke": joke_cmd,
    "dice": dice_cmd,
    "roll": roll_cmd,
    "slap": slap_cmd,
    "love": love_cmd,
    "help": help_cmd,
    "rules": rules_cmd,
    "id": id_cmd,
    "info": info_cmd,
}


async def set_commands():
    await bot.set_my_commands([
        BotCommand(command="start", description="بداية استخدام البوت"),
        BotCommand(command="help", description="قائمة كل الأوامر"),
        BotCommand(command="rules", description="قوانين الكروب"),
        BotCommand(command="id", description="يعرض آيدي العضو أو الكروب"),
        BotCommand(command="info", description="معلومات عن عضو (ريبلاي عليه)"),
        BotCommand(command="ban", description="حظر عضو (ريبلاي عليه)"),
        BotCommand(command="unban", description="فك الحظر عن عضو"),
        BotCommand(command="kick", description="طرد عضو"),
        BotCommand(command="mute", description="كتم عضو"),
        BotCommand(command="unmute", description="فك الكتم"),
        BotCommand(command="warn", description="إنذار عضو"),
        BotCommand(command="unwarn", description="إزالة إنذار عن عضو"),
        BotCommand(command="warns", description="عدد إنذارات عضو"),
        BotCommand(command="pin", description="تثبيت رسالة (ريبلاي عليها)"),
        BotCommand(command="unpin", description="إلغاء تثبيت رسالة"),
        BotCommand(command="promote", description="ترقية عضو لأدمن"),
        BotCommand(command="demote", description="تنزيل أدمن لعضو عادي"),
        BotCommand(command="joke", description="نكتة عراقية عشوائية"),
        BotCommand(command="dice", description="رمي نرد 🎲"),
        BotCommand(command="roll", description="رقم عشوائي"),
        BotCommand(command="slap", description="تضرب عضو بمزح (ريبلاي عليه)"),
        BotCommand(command="love", description="نسبة حب بين شخصين"),
    ])


async def main():
    logging.basicConfig(level=logging.INFO)
    await set_commands()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
