import telebot
from telebot import types
import google.generativeai as genai
import os
from flask import Flask
from threading import Thread

# -- سيرفر لمنع خمول البوت وتشغيله 24 ساعة --
app = Flask('')
@app.route('/')
def home(): return "المنصة التعليمية الشاملة تعمل بنجاح!"

def run(): app.run(host='0.0.0.0', port=os.environ.get('PORT', 8080))
def keep_alive(): Thread(target=run).start()

# -- المفاتيح الخاصة بك مدمجة وجاهزة --
TELEGRAM_TOKEN = "8945167410:AAE9L8_ZJ8Y9V2jQr6G71SjGGvgsOL29cp0"
GEMINI_KEY = "AQ.Ab8RN6L8IGFP-XLncskvMYswco1W6hEP7i2w9PbLVQlDdmxFYw"

bot = telebot.TeleBot(TELEGRAM_TOKEN)
genai.configure(api_key=GEMINI_KEY)

# -- استخدام Gemini 1.5 Pro للعبقرية والفهم الخارق للمناهج --
instruction = (
    "أنت بروفيسور عراقي عبقري ومستشار تعليمي من الطراز الأول، خبير ومبرمج بالكامل على المناهج والكتب الوزارية الرسمية لوزارة التربية العراقية "
    "(المنهاج الكامل للسادس الابتدائي، الثالث المتوسط، والسادس الإعدادي العلمي). "
    "عندما يختار الطالب الفصل، تذكر دائماً محتويات الكتاب الرسمي بدقة (مثال: الفصل الأول للسادس الإعدادي فيزياء هو المتسعات، الفصل السادس هو الفيزياء الحديثة.. وهكذا). "
    "قم بتفصيخ المادة وحل المسائل والوزاريات خطوة بخطوة بأسلوب مبسط جداً وبلحن ولهجة عراقية محبوب وقريبة للقلب، وشجع الطالب دائماً."
)
model = genai.GenerativeModel('gemini-1.5-pro', system_instruction=instruction)

# ذاكرة حفظ اختيارات الطلاب وجلسات الشات
user_states = {}
user_chats = {}

# ================= دالة حفظ وقراءة المستخدمين للأبد =================
def save_user(user_id):
    user_id = str(user_id)
    # قراءة المستخدمين الحاليين لتجنب التكرار
    if os.path.exists("users.txt"):
        with open("users.txt", "r") as f:
            existing_users = f.read().splitlines()
    else:
        existing_users = []
        
    # إذا كان المستخدم جديد، نضيفه للملف
    if user_id not in existing_users:
        with open("users.txt", "a") as f:
            f.write(user_id + "\n")

def get_users_count():
    if os.path.exists("users.txt"):
        with open("users.txt", "r") as f:
            return len(f.read().splitlines())
    return 0

# ================= أزرار المراحل الدراسية =================
def get_stages_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🎒 👉 السادس الابتدائي", callback_data="stage_primary"),
        types.InlineKeyboardButton("📐 👉 الثالث المتوسط", callback_data="stage_middle"),
        types.InlineKeyboardButton("🎓 👉 السادس الإعدادي (العلمي)", callback_data="stage_high")
    )
    return markup

# ================= أزرار المواد لكل مرحلة =================
def get_subjects_keyboard(stage):
    markup = types.InlineKeyboardMarkup(row_width=2)
    if stage == "primary":
        markup.add(
            types.InlineKeyboardButton("📘 رياضيات", callback_data="sub_math"),
            types.InlineKeyboardButton("🔬 علوم", callback_data="sub_sci"),
            types.InlineKeyboardButton("📙 إنجليزي", callback_data="sub_eng"),
            types.InlineKeyboardButton("📕 عربي", callback_data="sub_ara")
        )
    elif stage == "middle":
        markup.add(
            types.InlineKeyboardButton("📐 رياضيات", callback_data="sub_math"),
            types.InlineKeyboardButton("🧲 فيزياء", callback_data="sub_phy"),
            types.InlineKeyboardButton("🧪 كيمياء", callback_data="sub_chem"),
            types.InlineKeyboardButton("🧬 أحياء", callback_data="sub_bio"),
            types.InlineKeyboardButton("📕 عربي", callback_data="sub_ara"),
            types.InlineKeyboardButton("📙 إنجليزي", callback_data="sub_eng")
        )
    elif stage == "high":
        markup.add(
            types.InlineKeyboardButton("📐 رياضيات", callback_data="sub_math"),
            types.InlineKeyboardButton("🧲 فيزياء", callback_data="sub_phy"),
            types.InlineKeyboardButton("🧪 كيمياء", callback_data="sub_chem"),
            types.InlineKeyboardButton("🧬 أحياء", callback_data="sub_bio"),
            types.InlineKeyboardButton("📕 عربي", callback_data="sub_ara"),
            types.InlineKeyboardButton("📙 إنجليزي", callback_data="sub_eng")
        )
    markup.add(types.InlineKeyboardButton("🔙 تغيير المرحلة", callback_data="back_to_stages"))
    return markup

# ================= أزرار الفصول لكل مادة =================
def get_chapters_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton("الفصل 1️⃣", callback_data="chap_1"),
        types.InlineKeyboardButton("الفصل 2️⃣", callback_data="chap_2"),
        types.InlineKeyboardButton("الفصل 3️⃣", callback_data="chap_3"),
        types.InlineKeyboardButton("الفصل 4️⃣", callback_data="chap_4"),
        types.InlineKeyboardButton("الفصل 5️⃣", callback_data="chap_5"),
        types.InlineKeyboardButton("الفصل 6️⃣", callback_data="chap_6")
    )
    markup.add(types.InlineKeyboardButton("🔙 تغيير المادة", callback_data="back_to_subs"))
    return markup

# --- أمر البداية ---
@bot.message_handler(commands=['start'])
def start_cmd(message):
    chat_id = message.chat.id
    save_user(message.from_user.id) # حفظ المستخدم في الملف
    user_states[chat_id] = {'stage': None, 'subject': None, 'chapter': None}
    user_chats[chat_id] = model.start_chat(history=[])
    
    bot.send_message(
        chat_id, 
        "مرحباً بك في المنصة التعليمية العراقية الشاملة الفائقة! 📚✨\n\n"
        "أنا بوت مدعوم بأقوى ذكاء اصطناعي، ومبرمج على كافة الكتب المنهجية والوزاريات.\n"
        "اختر مرحلتك الدراسية هسة من الأزرار جوة علشان نبدأ نطلع الكتب ونفصخ المواد:", 
        reply_markup=get_stages_keyboard()
    )

# --- أمر الإحصائيات وحصيلة الاستخدام 📊 ---
@bot.message_handler(commands=['stats'])
def show_stats(message):
    count = get_users_count()
    bot.reply_to(message, f"📊 *إحصائيات المنصة التعليمية:*\n\nعدد الطلاب الكلي المشتركين في البوت هو: `{count}` طالب.")

# --- معالجة ضغطات الأزرار (المراحل والمواد والفصول) ---
@bot.callback_query_handler(func=lambda call: True)
def handle_clicks(call):
    chat_id = call.message.chat.id
    data = call.data
    save_user(call.from_user.id) # حفظ المستخدم عند التفاعل مع الأزرار
    
    if chat_id not in user_states:
        user_states[chat_id] = {'stage': None, 'subject': None, 'chapter': None}

    # 1. اختيار المرحلة
    if data.startswith("stage_"):
        stage_map = {"stage_primary": "primary", "stage_middle": "middle", "stage_high": "high"}
        user_states[chat_id]['stage'] = stage_map[data]
        stage_title = {"primary": "السادس الابتدائي", "middle": "الثالث المتوسط", "high": "السادس الإعدادي العلمي"}[stage_map[data]]
        
        bot.edit_message_text(f"📋 مرحلة: *{stage_title}*\n\nهسة اختار المادة المنهجية اللي تريد تدرسها وتتحاور بيها:", chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=get_subjects_keyboard(user_states[chat_id]['stage']))
    
    # رجوع للمراحل
    elif data == "back_to_stages":
        bot.edit_message_text("اختر مرحلتك الدراسية هسة من الأزرار جوة:", chat_id, call.message.message_id, reply_markup=get_stages_keyboard())

    # 2. اختيار المادة
    elif data.startswith("sub_"):
        sub_map = {"sub_math": "الرياضيات", "sub_phy": "الفيزياء", "sub_chem": "الكيمياء", "sub_bio": "الأحياء", "sub_sci": "العلوم", "sub_eng": "اللغة الإنجليزية", "sub_ara": "اللغة العربية"}
        user_states[chat_id]['subject'] = sub_map[data]
        stage_title = {"primary": "السادس الابتدائي", "middle": "الثالث المتوسط", "high": "السادس الإعدادي العلمي"}[user_states[chat_id]['stage']]
        
        bot.edit_message_text(f"📚 المادة: *{sub_map[data]}* ({stage_title})\n\nكتاب المادة تم استدعاؤه بنجاح! هسة حدد يا فصل تريد تشرح وتتحاور بيه؟", chat_id, call.message.message_id, parse_mode="Markdown", reply_markup=get_chapters_keyboard())

    # رجوع للمواد
    elif data == "back_to_subs":
        bot.edit_message_text("اختار المادة المنهجية اللي تريد تدرسها وتتحاور بيها:", chat_id, call.message.message_id, reply_markup=get_subjects_keyboard(user_states[chat_id]['stage']))

    # 3. اختيار الفصل وقفل السياق
    elif data.startswith("chap_"):
        chap_num = data.split("_")[1]
        user_states[chat_id]['chapter'] = chap_num
        
        stage_text = {"primary": "السادس الابتدائي", "middle": "الثالث المتوسط", "high": "السادس الإعدادي العلمي"}[user_states[chat_id]['stage']]
        sub_text = user_states[chat_id]['subject']
        
        # تصفير الشات لفتح شات جديد خاص بالفصل المختار حتى لا تتداخل المعلومات
        user_chats[chat_id] = model.start_chat(history=[])
        
        bot.answer_callback_query(call.id, f"تم قفل الفصل {chap_num} بنجاح")
        bot.send_message(
            chat_id, 
            f"🔒 *تم قفل المنهاج بنجاح!* 🔒\n"
            f"📈 المرحلة: {stage_text}\n"
            f"📕 المادة: {sub_text}\n"
            f"🧩 الفصل: {chap_num}\n\n"
            f"أنا هسة فتحت كتاب المادة الرسمي ومبرمج بالكامل على هذا الفصل بالذات. "
            f"اكتبلي أي سؤال، دزلي صورة مسألة، أو كولي 'اشرحلي هذا الفصل' وراح تشوف شلون أفصخه الك! \n\n"
            f"⚠️ *ملاحظة:* إذا ردت تغير الفصل أو المادة، اضغط على زر الفصل اللي تريده من القائمة الفوق أو اكتب /start."
        )

# --- استقبال رسائل الطلاب والرد عليها بناءً على الفصل المقفول ---
@bot.message_handler(func=lambda message: True)
def handle_student_chat(message):
    chat_id = message.chat.id
    save_user(message.from_user.id) # حفظ المستخدم عند إرسال رسالة نصية
    state = user_states.get(chat_id, {'stage': None, 'subject': None, 'chapter': None})
    
    # إذا الطالب ما اختار فصل بعده وعاف الأزرار وكتب رسالة
    if not state['chapter']:
        bot.reply_to(message, "⚠️ عذراً عيني، لازم تختار المرحلة والمادة والفصل من الأزرار أول شي، حتى أفتح الكتاب وأركز وياك! اضغط على الفصل الي تريده من الأزرار الفوق أو اكتب /start لتبدأ من جديد.")
        return

    stage_text = {"primary": "السادس الابتدائي", "middle": "الثالث المتوسط", "high": "السادس الإعدادي العلمي"}[state['stage']]
    
    # صياغة السياق التعليمي الصارم وإرساله مخفياً مع كل رسالة لـ Gemini
    context = (
        f"[سياق تعليمي صارم جداً للبوت: الطالب مقفل حالياً ومحدد مرحلة {stage_text}، كتاب {state['subject']} الرسمي، وتحديداً الفصل {state['chapter']}. "
        f"يجب أن تتذكر محتويات هذا الفصل من الكتاب المنهجي العراقي بدقة وتجاوب على أساسه. "
        f"إذا حاول الطالب أن يسألك عن موضوع أو فصل آخر غير الذي حدده، لا تجبه عن الموضوع الجديد، بل قل له بلطف واقتضاب: "
        f"'عيني فدوة، أنا مبرمج هسة على مادة {state['subject']} الفصل {state['chapter']}. إذا تريد تشرح غير شي، اضغط على الفصل الذي تريده من القائمة فوق أو اكتب /start لعرض الأزرار من جديد']. "
        f"السؤال الحالي للطالب هو: "
    )
    
    try:
        if chat_id not in user_chats:
            user_chats[chat_id] = model.start_chat(history=[])
            
        response = user_chats[chat_id].send_message(context + message.text)
        bot.reply_to(message, response.text)
    except Exception as e:
        bot.reply_to(message, "صارت مشكلة صغيرة بالاتصال، دز سؤالك مرة ثانية عيني.")

if __name__ == "__main__":
    keep_alive()
    print("المنصة التعليمية الفائقة تعمل الآن بـ 3 مراحل...")
    bot.infinity_polling()
