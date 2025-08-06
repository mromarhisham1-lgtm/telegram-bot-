import json  
import re  
import requests  
import difflib  
import numpy as np  
from sentence_transformers import SentenceTransformer  
from pyrogram import Client, filters  
from pyrogram.types import (  
    InlineKeyboardMarkup, InlineKeyboardButton, Message,  
    MenuButtonWebApp, WebAppInfo  
)  
  
# ---------- إعدادات البوت ----------  
API_ID = 23476878  
API_HASH = "d260a73ec7b75b0ec76a2a1215073248"  
BOT_TOKEN = "8479941819:AAGIMxfl5FHvDHtTn2OLvGw_ZL9prZttlDg"  
CHANNEL_USERNAME = "@mmyy869"  
LANG_PREF = {}  
ADMIN_IDS = [7822658568, 7462343463]  
  
app = Client("search_bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)  
  
# ---------- تحميل البيانات ----------  
def load_data():  
    with open("data.json", encoding="utf-8") as f:  
        return json.load(f)  
  
data = load_data()  
  
# ---------- نموذج الذكاء الاصطناعي ----------  
model = SentenceTransformer('paraphrase-MiniLM-L6-v2')  
  
def preprocess(text):  
    text = text.lower()  
    text = re.sub(r'[ًٌٍَـ]', '', text)  
    text = re.sub(r'[أإآا]', 'ا', text)  
    text = re.sub(r'[ة]', 'ه', text)  
    text = re.sub(r'[ئء]', 'ي', text)  
    text = re.sub(r'[^\w\s]', '', text)  
    text = re.sub(r'\d', '', text)  
    text = text.strip()  
    return text  
  
def match_ai(query, target):  
    q = preprocess(query)  
    t = preprocess(target)  
    embeddings = model.encode([q, t])  
    sim = np.dot(embeddings[0], embeddings[1]) / (np.linalg.norm(embeddings[0]) * np.linalg.norm(embeddings[1]))  
    return sim >= 0.8  # ← عدل النسبة لو حبيت  
  
def is_user_subscribed(user_id):  
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMember"  
    params = {"chat_id": CHANNEL_USERNAME, "user_id": user_id}  
    response = requests.get(url, params=params).json()  
    try:  
        status = response["result"]["status"]  
        return status in ["member", "administrator", "creator"]  
    except:  
        return False  
  
@app.on_message(filters.command("start") & filters.private)  
async def start(client, message):  
    user_id = message.from_user.id  
    if not is_user_subscribed(user_id):  
        return await message.reply(  
            "📢 اشترك في القناة أولاً لاستخدام البوت:",  
            reply_markup=InlineKeyboardMarkup([  
                [InlineKeyboardButton("🔔 الاشتراك في القناة", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}")],  
                [InlineKeyboardButton("✅ تحققت من الاشتراك", callback_data="check_sub")]  
            ])  
        )  
    await send_language_selection(message)  
  
@app.on_callback_query(filters.regex("check_sub"))  
async def check_subscription(client, callback_query):  
    if is_user_subscribed(callback_query.from_user.id):  
        await callback_query.message.delete()  
        await send_language_selection(callback_query.message)  
    else:  
        await callback_query.answer("❌ تأكد من الاشتراك أولاً", show_alert=True)  
  
async def send_language_selection(message: Message):  
    LANG_PREF[message.from_user.id] = None  
    await message.reply(  
        "اختر لغة البحث أولا:",  
        reply_markup=InlineKeyboardMarkup([  
            [InlineKeyboardButton("🔍 العربية", callback_data="lang_ar")],  
            [InlineKeyboardButton("🔍 الإنجليزية", callback_data="lang_en")],  
            [InlineKeyboardButton("🌐 كلاهما", callback_data="lang_both")]  
        ])  
    )  
  
@app.on_callback_query(filters.regex(r"lang_(ar|en|both)"))  
async def set_language(client, callback_query):  
    lang = callback_query.data.split("_")[1]  
    LANG_PREF[callback_query.from_user.id] = lang  
    await callback_query.answer(f"تم اختيار لغة البحث: {lang.upper()}", show_alert=True)  
    lang_name = "العربية" if lang == "ar" else "الإنجليزية" if lang == "en" else "كلاهما"  
    await callback_query.message.reply(  
        f"✅ تم اختيار اللغة: {lang_name}\n✏️ اكتب ما تود البحث عنه أو اختر من الأزرار التالية:",  
        reply_markup=InlineKeyboardMarkup([  
            [InlineKeyboardButton("📺 المسلسلات", callback_data="send_series")],  
            [InlineKeyboardButton("🎬 الأفلام", callback_data="send_movies")]  
        ])  
    )  
    await callback_query.answer()  
  
@app.on_callback_query(filters.regex("send_series"))  
async def send_series(client, callback_query):  
    lang = LANG_PREF.get(callback_query.from_user.id)  
    if not lang:  
        return await callback_query.answer("❗ اختر لغة البحث أولاً", show_alert=True)  
  
    result_list = []  
    for item in data:  
        if not item["name_en"].strip().startswith("•"):  
            name = item["name_ar"] if lang == "ar" else item["name_en"] if lang == "en" else f'{item["name_ar"]} | {item["name_en"]}'  
            result_list.append(f"• [{name}]({item['link']})")  
  
    if not result_list:  
        return await callback_query.message.reply("❌ لا توجد مسلسلات.", disable_web_page_preview=True)  
  
    batch_size = 99  
    for i in range(0, len(result_list), batch_size):  
        batch = result_list[i:i + batch_size]  
        text = "\n".join(batch)  
        await callback_query.message.reply(text, disable_web_page_preview=True, protect_content=True)  
  
@app.on_callback_query(filters.regex("send_movies"))  
async def send_movies(client, callback_query):  
    lang = LANG_PREF.get(callback_query.from_user.id)  
    if not lang:  
        return await callback_query.answer("❗ اختر لغة البحث أولاً", show_alert=True)  
  
    result = ""  
    for item in data:  
        if item["name_en"].strip().startswith("•"):  
            name = item["name_ar"] if lang == "ar" else item["name_en"] if lang == "en" else f'{item["name_ar"]} | {item["name_en"]}'  
            result += f"• [{name}]({item['link']})\n"  
  
    await callback_query.message.reply(result or "لا توجد أفلام.", disable_web_page_preview=True, protect_content=True)  
  
@app.on_message(filters.text & filters.private)  
async def search(client, message):  
    user_id = message.from_user.id  
    if not is_user_subscribed(user_id):  
        return await message.reply(  
            "📢 اشترك في القناة أولاً لاستخدام البوت.",  
            reply_markup=InlineKeyboardMarkup([  
                [InlineKeyboardButton("🔔 الاشتراك في القناة", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}")],  
                [InlineKeyboardButton("✅ تحققت من الاشتراك", callback_data="check_sub")]  
            ])  
        )  
  
    lang = LANG_PREF.get(user_id)  
    if not lang:  
        return await message.reply("❗ يجب اختيار لغة البحث أولاً باستخدام الأزرار.")  
  
    query = message.text  
    result = ""  
    for item in data:  
        names = []  
        if lang in ("both", "ar"):  
            names.append(item["name_ar"])  
        if lang in ("both", "en"):  
            names.append(item["name_en"])  
        if any(match_ai(query, name) for name in names):  
            name = item["name_ar"] if lang == "ar" else item["name_en"] if lang == "en" else f'{item["name_ar"]} | {item["name_en"]}'  
            result += f"• [{name}]({item['link']})\n"  
  
    await message.reply(result or "❌ لم يتم العثور على نتائج.", disable_web_page_preview=True, protect_content=True)  
  
    if not result:  
        for admin_id in ADMIN_IDS:  
            try:  
                await client.send_message(  
                    admin_id,  
                    f"📩 استفسار جديد من المستخدم:\n\n"  
                    f"👤 الاسم: {message.from_user.first_name}\n"  
                    f"💬 الرسالة: {message.text}"  
                )  
            except Exception as e:  
                print(f"خطأ أثناء إرسال الرسالة للمشرف {admin_id}: {e}")  
  
app.run()
