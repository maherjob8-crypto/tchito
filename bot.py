import telebot
from telebot import types
import sqlite3
import requests
import uuid

# ================= الإعدادات الأساسية =================
BOT_TOKEN = '8051024650:AAFKkmGOBrVl77jjiJzoVBCEW8IdUW-cnYc'
bot = telebot.TeleBot(BOT_TOKEN)

ADMIN_IDS = [7119986980, 5812142572]  # ضع الآيدي الخاص بك هنا
CHANNEL_USERNAME = '@TCHITOSTORE'  
SUPPORT_USERNAME = '@Syreaible'  

PAYMENT_METHODS = """





💰 **طرق الدفع المتاحة:**


1- سيرياتيل كاش


09046671



2- شام كاش    




1060539e764346e8106233ba0e1896b9






بعد التحويل، أرسل (المبلغ) ثم (رقم العملية).




"""
# ================= إعدادات الـ API =================
API_TOKEN = "syriana-977e61f2d63e8620ad56cc6ec2c2dbdabd185e882ea1a6d5540c8ad0db00e33e"
API_BASE_URL = "https://api.market-almlk.com/client/api"

# دالة الاستدعاء الأوتوماتيكي
def place_api_order(product_api_id, user_input, qty=1):
    url = f"{API_BASE_URL}/newOrder/{product_api_id}/params"
    
    headers = {
        "api-token": API_TOKEN
    }
    
    # المعاملات تُمرر في الرابط حسب التوثيق
    params = {
        "qty": qty,
        "order_uuid": str(uuid.uuid4()),
        "user_ref": user_input,  # تم استخدام user_ref لتمرير آيدي اللاعب
        "player_id": user_input  # كإجراء احتياطي لبعض الخدمات
    }
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        return response.json()
    except Exception as e:
        return {"status": "error", "msg": "فشل الاتصال بالسيرفر الأساسي."}

# ================= إدارة قاعدة البيانات =================
user_states = {}

def get_db():
    conn = sqlite3.connect('cheeto_v5.db', check_same_thread=False)
    return conn, conn.cursor()

def init_db():
    conn, c = get_db()
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, balance REAL DEFAULT 0, is_banned INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, image_id TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, cat_id INTEGER, name TEXT, desc TEXT, req_input TEXT)''')
    # تمت إضافة api_id لربط الباقة بالخدمة في الموقع
    c.execute('''CREATE TABLE IF NOT EXISTS packages (id INTEGER PRIMARY KEY AUTOINCREMENT, prod_id INTEGER, name TEXT, price REAL, api_id INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, item_name TEXT, user_info TEXT, price REAL, status TEXT DEFAULT 'pending', api_order_id TEXT)''')
    conn.commit()

init_db()

# ================= الوظائف المساعدة والقوائم =================
def is_sub(user_id):
    try:
        status = bot.get_chat_member(CHANNEL_USERNAME, user_id).status
        return status in ['member', 'administrator', 'creator']
    except: return False

def is_admin(user_id):
    return user_id in ADMIN_IDS

def admin_main_markup():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📁 إدارة الأقسام والمنتجات", callback_data="adm_cats"),
        types.InlineKeyboardButton("👤 إدارة المستخدمين", callback_data="adm_users"),
        types.InlineKeyboardButton("💰 شحن رصيد لمستخدم", callback_data="adm_manual_charge"),
        types.InlineKeyboardButton("📣 إرسال إذاعة", callback_data="adm_broadcast")
    )
    return markup

def user_main_markup():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🛒 تصفح المتجر", callback_data="usr_cats"),
        types.InlineKeyboardButton("💰 شحن الرصيد", callback_data="usr_deposit"),
        types.InlineKeyboardButton("👤 حسابي", callback_data="usr_profile"),
        types.InlineKeyboardButton("🎧 تواصل مع الدعم", url=f"https://t.me/{SUPPORT_USERNAME[1:]}")
    )
    return markup

# ================= الأوامر ورسالة الترحيب =================
@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id
    uname = message.from_user.username or "Guest"
    
    conn, c = get_db()
    c.execute("INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)", (uid, uname))
    conn.commit()

    if not is_sub(uid):
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("اشترك هنا 📢", url=f"https://t.me/{CHANNEL_USERNAME[1:]}"))
        kb.add(types.InlineKeyboardButton("✅ تحقق من الاشتراك", callback_data="verify_sub"))
        bot.send_message(uid, "أهلاً بك! يرجى الاشتراك في القناة أولاً:", reply_markup=kb)
        return

    c.execute("SELECT balance FROM users WHERE user_id=?", (uid,))
    bal = c.fetchone()[0]

    welcome_msg = (
        f"أهلاً بك يا {message.from_user.first_name} في بوت شيتو 🛒✨\n\n"
        f"💳 **معلومات حسابك:**\n"
        f"🆔 الآيدي الخاص بك: `{uid}`\n"
        f"💰 رصيدك الحالي: {bal:g} ل.س\n\n"
        f"تفضل باختيار ما يناسبك من القائمة أدناه 👇"
    )

    if is_admin(uid):
        bot.send_message(uid, "👑 أهلاً بك في لوحة تحكم الإدارة (شيتو):", reply_markup=admin_main_markup())
    else:
        bot.send_message(uid, welcome_msg, parse_mode="Markdown", reply_markup=user_main_markup())

# ================= معالجة الكول باك =================
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    uid = call.from_user.id
    data = call.data
    conn, c = get_db()

    # ------------------ (قسم الإدارة) ------------------
    if data == "adm_cats" and is_admin(uid):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("➕ إضافة قسم جديد", callback_data="adm_add_cat"))
        c.execute("SELECT id, name FROM categories")
        for row in c.fetchall():
            kb.add(types.InlineKeyboardButton(f"📁 {row[1]}", callback_data=f"adm_edit_cat_{row[0]}"))
        bot.edit_message_text("📁 إدارة الأقسام:\nاختر قسماً لإدارته أو أضف جديداً:", uid, call.message.message_id, reply_markup=kb)

    elif data == "adm_add_cat" and is_admin(uid):
        msg = bot.send_message(uid, "أرسل اسم القسم الجديد:")
        bot.register_next_step_handler(msg, process_add_cat_name)

    elif data.startswith("adm_edit_cat_") and is_admin(uid):
        cat_id = data.split("_")[3]
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("➕ إضافة منتج/لعبة", callback_data=f"adm_add_prod_{cat_id}"))
        c.execute("SELECT id, name FROM products WHERE cat_id=?", (cat_id,))
        for p in c.fetchall():
            kb.add(types.InlineKeyboardButton(f"🎮 {p[1]}", callback_data=f"adm_edit_prod_{p[0]}"))
        kb.add(types.InlineKeyboardButton("🗑️ حذف القسم كاملاً", callback_data=f"adm_del_cat_{cat_id}"))
        kb.add(types.InlineKeyboardButton("🔙 رجوع", callback_data="adm_cats"))
        bot.edit_message_text("إدارة المنتجات داخل هذا القسم:", uid, call.message.message_id, reply_markup=kb)

    elif data.startswith("adm_del_cat_") and is_admin(uid):
        cat_id = data.split("_")[3]
        c.execute("SELECT id FROM products WHERE cat_id=?", (cat_id,))
        for (pid,) in c.fetchall():
            c.execute("DELETE FROM packages WHERE prod_id=?", (pid,))
        c.execute("DELETE FROM products WHERE cat_id=?", (cat_id,))
        c.execute("DELETE FROM categories WHERE id=?", (cat_id,))
        conn.commit()
        bot.answer_callback_query(call.id, "✅ تم الحذف")
        callback_handler(type('obj', (object,), {'from_user': call.from_user, 'data': 'adm_cats', 'message': call.message}))

    elif data.startswith("adm_add_prod_") and is_admin(uid):
        cat_id = data.split("_")[3]
        msg = bot.send_message(uid, "أرسل بيانات المنتج بالصيغة:\n(الاسم - الوصف - المطلوب من العميل)\nمثال: فري فاير - شحن نظامي - الآيدي الخاص باللاعب")
        bot.register_next_step_handler(msg, lambda m: process_add_prod_final(m, cat_id))

    elif data.startswith("adm_edit_prod_") and is_admin(uid):
        prod_id = data.split("_")[3]
        c.execute("SELECT name FROM products WHERE id=?", (prod_id,))
        prod_name = c.fetchone()[0]
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(types.InlineKeyboardButton("➕ إضافة باقة (مع الربط بالـ API)", callback_data=f"adm_add_pkg_{prod_id}"))
        c.execute("SELECT id, name, price, api_id FROM packages WHERE prod_id=?", (prod_id,))
        for pkg in c.fetchall():
            kb.add(types.InlineKeyboardButton(f"❌ حذف: {pkg[1]} ({pkg[2]:g} ل.س) [API:{pkg[3]}]", callback_data=f"adm_del_pkg_{pkg[0]}"))
        kb.add(types.InlineKeyboardButton("🗑️ حذف المنتج كاملاً", callback_data=f"adm_del_prod_{prod_id}"))
        bot.edit_message_text(f"إدارة باقات ( {prod_name} ):", uid, call.message.message_id, reply_markup=kb)

    elif data.startswith("adm_add_pkg_") and is_admin(uid):
        prod_id = data.split("_")[3]
        msg = bot.send_message(uid, "أرسل بيانات الباقة بالصيغة:\n(الاسم - السعر - آيدي الخدمة بموقع الشحن)\n\nمثال: 325 جوهرة - 15000 - 512")
        bot.register_next_step_handler(msg, lambda m: process_add_pkg_final(m, prod_id))

    elif data.startswith("adm_del_pkg_") and is_admin(uid):
        pkg_id = data.split("_")[3]
        c.execute("DELETE FROM packages WHERE id=?", (pkg_id,))
        conn.commit()
        bot.answer_callback_query(call.id, "✅ تم حذف الباقة")
        bot.delete_message(uid, call.message.message_id)

    elif data.startswith("adm_del_prod_") and is_admin(uid):
        prod_id = data.split("_")[3]
        c.execute("DELETE FROM packages WHERE prod_id=?", (prod_id,))
        c.execute("DELETE FROM products WHERE id=?", (prod_id,))
        conn.commit()
        bot.answer_callback_query(call.id, "✅ تم حذف المنتج وباقاته")
        bot.delete_message(uid, call.message.message_id)

    # (إدارة المستخدمين والشحن)
    elif data == "adm_users" and is_admin(uid):
        msg = bot.send_message(uid, "أرسل آيدي (ID) المستخدم:")
        bot.register_next_step_handler(msg, process_user_search)
    elif data.startswith("adm_ban_") and is_admin(uid):
        tid = data.split("_")[2]
        c.execute("UPDATE users SET is_banned=1 WHERE user_id=?", (tid,))
        conn.commit()
        bot.answer_callback_query(call.id, "🚫 تم الحظر")
    elif data.startswith("adm_unban_") and is_admin(uid):
        tid = data.split("_")[2]
        c.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (tid,))
        conn.commit()
        bot.answer_callback_query(call.id, "✅ تم فك الحظر")

    elif data == "adm_manual_charge" and is_admin(uid):
        msg = bot.send_message(uid, "أرسل: (الآيدي - المبلغ)")
        bot.register_next_step_handler(msg, process_manual_charge)
    elif data == "adm_broadcast" and is_admin(uid):
        msg = bot.send_message(uid, "أرسل رسالة الإذاعة:")
        bot.register_next_step_handler(msg, process_broadcast)

    elif data.startswith("adm_appr_") and is_admin(uid):
        _, _, tid, amt = data.split("_")
        c.execute("UPDATE users SET balance = balance + ? WHERE user_id=?", (float(amt), int(tid)))
        conn.commit()
        bot.edit_message_text("✅ تمت الموافقة على الشحن بنجاح.", uid, call.message.message_id)
        try: bot.send_message(int(tid), f"🎉 تم إضافة {float(amt):g} ل.س لرصيدك.")
        except: pass
    elif data.startswith("adm_reje_") and is_admin(uid):
        tid = data.split("_")[2]
        bot.edit_message_text("❌ تم رفض الشحن.", uid, call.message.message_id)
        try: bot.send_message(int(tid), "❌ عذراً، تم رفض طلب الشحن الخاص بك.")
        except: pass

    # ------------------ (قسم المستخدمين - تصفح وشراء) ------------------
    elif data == "usr_cats":
        c.execute("SELECT id, name FROM categories")
        cats = c.fetchall()
        if not cats:
            bot.answer_callback_query(call.id, "المتجر قيد التجهيز حالياً ⏳")
            return
        kb = types.InlineKeyboardMarkup(row_width=2)
        for row in cats:
            kb.add(types.InlineKeyboardButton(row[1], callback_data=f"usr_cat_view_{row[0]}"))
        bot.send_message(uid, "📂 اختر القسم المناسب:", reply_markup=kb)

    elif data.startswith("usr_cat_view_"):
        cat_id = data.split("_")[3]
        c.execute("SELECT name, image_id FROM categories WHERE id=?", (cat_id,))
        cat_info = c.fetchone()
        c.execute("SELECT id, name FROM products WHERE cat_id=?", (cat_id,))
        prods = c.fetchall()
        
        kb = types.InlineKeyboardMarkup(row_width=1)
        for p in prods:
            kb.add(types.InlineKeyboardButton(f"🎮 {p[1]}", callback_data=f"usr_prod_view_{p[0]}"))
        kb.add(types.InlineKeyboardButton("🔙 عودة للأقسام", callback_data="usr_cats"))
        
        caption = f"📦 قسم: {cat_info[0]}\nاختر المنتج:"
        if cat_info[1]: bot.send_photo(uid, cat_info[1], caption=caption, reply_markup=kb)
        else: bot.send_message(uid, caption, reply_markup=kb)

    elif data.startswith("usr_prod_view_"):
        prod_id = data.split("_")[3]
        c.execute("SELECT name, desc FROM products WHERE id=?", (prod_id,))
        prod = c.fetchone()
        c.execute("SELECT id, name, price FROM packages WHERE prod_id=?", (prod_id,))
        pkgs = c.fetchall()
        
        if not pkgs:
            bot.answer_callback_query(call.id, "لا توجد باقات متاحة حالياً.", show_alert=True)
            return

        kb = types.InlineKeyboardMarkup(row_width=1)
        for pkg in pkgs:
            kb.add(types.InlineKeyboardButton(f"💎 {pkg[1]} - {pkg[2]:g} ل.س", callback_data=f"usr_buy_pkg_{pkg[0]}"))
        
        bot.send_message(uid, f"🎮 **{prod[0]}**\n📝 الوصف: {prod[1]}\n\n👇 اختر الباقة:", parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("usr_buy_pkg_"):
        pkg_id = data.split("_")[3]
        c.execute("SELECT name, price, prod_id, api_id FROM packages WHERE id=?", (pkg_id,))
        pkg = c.fetchone()
        c.execute("SELECT name, req_input FROM products WHERE id=?", (pkg[2],))
        prod = c.fetchone()

        msg = bot.send_message(uid, f"📌 لإتمام شراء باقة ({pkg[0]})\nيرجى إرسال المطلوب أدناه:\n\n**{prod[1]}**", parse_mode="Markdown")
        bot.register_next_step_handler(msg, lambda m: process_order_info(m, pkg_id, prod[0], pkg[0], pkg[1], pkg[3]))

    # === تأكيد الطلب والربط بالـ API ===
    elif data == "usr_confirm_order":
        if uid not in user_states:
            bot.answer_callback_query(call.id, "انتهت صلاحية الطلب، يرجى المحاولة مجدداً.", show_alert=True)
            return
            
        order = user_states[uid]
        c.execute("SELECT balance FROM users WHERE user_id=?", (uid,))
        bal = c.fetchone()[0]
        
        if bal >= order['price']:
            bot.edit_message_text("⏳ جاري تنفيذ الطلب والتواصل مع السيرفر الرئيسي...", uid, call.message.message_id)
            
            # استدعاء دالة الـ API
            api_res = place_api_order(order['api_id'], order['info'])
            
            if api_res.get('status') == 'OK':
                # العملية تمت بنجاح في السيرفر!
                new_bal = bal - order['price']
                api_order_id = api_res['data']['order_id']
                
                c.execute("UPDATE users SET balance=? WHERE user_id=?", (new_bal, uid))
                c.execute("INSERT INTO orders (user_id, item_name, user_info, price, status, api_order_id) VALUES (?, ?, ?, ?, 'done', ?)", 
                          (uid, order['item'], order['info'], order['price'], api_order_id))
                conn.commit()
                
                bot.edit_message_text(f"✅ **تم الشحن بنجاح!**\n\nرقم طلب السيرفر: `{api_order_id}`\nرصيدك المتبقي: {new_bal:g} ل.س\n\nنتمنى لك وقتاً ممتعاً! 🎮", uid, call.message.message_id, parse_mode="Markdown")
                
                # إشعار للأدمن بنجاح الشحن الآلي
                for admin in ADMIN_IDS:
                    try: bot.send_message(admin, f"🚀 **شحن تلقائي ناجح عبر الـ API:**\n👤 المستخدم: `{uid}`\n📦 المنتج: {order['item']}\n📝 الآيدي المدخل: `{order['info']}`\n💰 تم خصم: {order['price']:g} ل.س\n✅ رقم الطلب: `{api_order_id}`", parse_mode="Markdown")
                    except: pass
            else:
                # خطأ من السيرفر (رصيد غير كافٍ للوكيل، أو الآيدي غلط، الخ)
                error_msg = api_res.get('msg', 'خطأ غير معروف في سيرفر الشحن.')
                bot.edit_message_text(f"❌ **فشل تنفيذ الطلب!**\n\nالسبب: {error_msg}\n*لم يتم خصم الرصيد من حسابك.*", uid, call.message.message_id, parse_mode="Markdown")
                
            del user_states[uid]
        else:
            bot.answer_callback_query(call.id, "❌ رصيدك غير كافٍ! يرجى الشحن أولاً.", show_alert=True)

    elif data == "usr_cancel_order":
        if uid in user_states: del user_states[uid]
        bot.edit_message_text("❌ تم إلغاء الطلب.", uid, call.message.message_id)

    elif data == "usr_profile":
        c.execute("SELECT balance FROM users WHERE user_id=?", (uid,))
        bal = c.fetchone()[0]
        c.execute("SELECT COUNT(*), SUM(price) FROM orders WHERE user_id=? AND status='done'", (uid,))
        stats = c.fetchone()
        msg = f"👤 **حسابك الشخصي:**\n🆔 الآيدي: `{uid}`\n💰 الرصيد المتاح: {bal:g} ل.س\n\n🛒 طلباتك الناجحة: {stats[0]} طلب\n💳 إجمالي مصروفك: {stats[1] or 0:g} ل.س"
        bot.send_message(uid, msg, parse_mode="Markdown")

    elif data == "usr_deposit":
        msg = bot.send_message(uid, f"{PAYMENT_METHODS}\n\nأرسل **المبلغ** الذي قمت بتحويله (أرقام فقط):", parse_mode="Markdown")
        bot.register_next_step_handler(msg, process_deposit_amount)

    elif data == "verify_sub":
        if is_sub(uid):
            bot.delete_message(uid, call.message.message_id)
            start(call.message)
        else: bot.answer_callback_query(call.id, "لم تشترك بعد!", show_alert=True)

# ================= معالجات الخطوات =================
def process_add_cat_name(message):
    name = message.text
    msg = bot.send_message(message.chat.id, "أرسل صورة للقسم (أو 'لا'):")
    bot.register_next_step_handler(msg, lambda m: process_add_cat_final(m, name))

def process_add_cat_final(message, name):
    img = message.photo[-1].file_id if message.photo else None
    conn, c = get_db()
    c.execute("INSERT INTO categories (name, image_id) VALUES (?, ?)", (name, img))
    conn.commit()
    bot.send_message(message.chat.id, "✅ تم إضافة القسم.")

def process_add_prod_final(message, cat_id):
    try:
        n, d, r = message.text.split('-')
        conn, c = get_db()
        c.execute("INSERT INTO products (cat_id, name, desc, req_input) VALUES (?, ?, ?, ?)", (cat_id, n.strip(), d.strip(), r.strip()))
        conn.commit()
        bot.send_message(message.chat.id, "✅ تم إضافة المنتج. أضف باقات له الآن.")
    except: bot.send_message(message.chat.id, "❌ خطأ في الصيغة! (الاسم - الوصف - المطلوب)")

def process_add_pkg_final(message, prod_id):
    try:
        n, p, api = message.text.split('-')
        conn, c = get_db()
        c.execute("INSERT INTO packages (prod_id, name, price, api_id) VALUES (?, ?, ?, ?)", (prod_id, n.strip(), float(p.strip()), int(api.strip())))
        conn.commit()
        bot.send_message(message.chat.id, "✅ تم إضافة الباقة وربطها بالـ API بنجاح.")
    except: bot.send_message(message.chat.id, "❌ خطأ! الصيغة الصحيحة: (اسم الباقة - السعر - آيدي الخدمة بالموقع)")

def process_order_info(message, pkg_id, prod_name, pkg_name, price, api_id):
    uid = message.from_user.id
    user_info = message.text
    
    user_states[uid] = {
        'pkg_id': pkg_id,
        'info': user_info,
        'item': f"{prod_name} - {pkg_name}",
        'price': price,
        'api_id': api_id
    }
    
    kb = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("تأكيد وشحن فوري ✅", callback_data="usr_confirm_order"),
        types.InlineKeyboardButton("إلغاء ❌", callback_data="usr_cancel_order")
    )
    bot.send_message(uid, f"📦 **مراجعة الطلب:**\n\nالمنتج: {prod_name} - {pkg_name}\nالمعلومات المدخلة: `{user_info}`\n💰 السعر: {price:g} ل.س\n\nهل أنت متأكد من الشحن؟", parse_mode="Markdown", reply_markup=kb)

def process_user_search(message):
    try:
        tid = int(message.text)
        conn, c = get_db()
        c.execute("SELECT username, balance, is_banned FROM users WHERE user_id=?", (tid,))
        u = c.fetchone()
        if not u: return bot.send_message(message.chat.id, "❌ المستخدم غير مسجل.")
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("فك الحظر ✅" if u[2] == 1 else "حظر المستخدم 🚫", callback_data=f"adm_unban_{tid}" if u[2] == 1 else f"adm_ban_{tid}"))
        bot.send_message(message.chat.id, f"👤 المستخدم: @{u[0]}\n💰 الرصيد: {u[1]:g} ل.س\n🚫 محظور: {'نعم' if u[2] == 1 else 'لا'}", reply_markup=kb)
    except: pass

def process_manual_charge(message):
    try:
        tid, amt = message.text.split('-')
        conn, c = get_db()
        c.execute("UPDATE users SET balance = balance + ? WHERE user_id=?", (float(amt), int(tid)))
        conn.commit()
        bot.send_message(message.chat.id, "✅ تم الشحن.")
        try: bot.send_message(int(tid), f"💰 تم إضافة {float(amt):g} ل.س لرصيدك.")
        except: pass
    except: bot.send_message(message.chat.id, "❌ خطأ! (الآيدي - المبلغ)")

def process_broadcast(message):
    conn, c = get_db()
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    count = 0
    for u in users:
        try:
            bot.copy_message(u[0], message.chat.id, message.message_id)
            count += 1
        except: pass
    bot.send_message(message.chat.id, f"✅ تمت الإذاعة لـ {count} مستخدم.")

def process_deposit_amount(message):
    try:
        amt = float(message.text)
        msg = bot.send_message(message.chat.id, "أرسل الآن **رقم العملية** للتحقق:")
        bot.register_next_step_handler(msg, lambda m: process_deposit_final(m, amt))
    except: bot.send_message(message.chat.id, "❌ أرقام فقط.")

def process_deposit_final(message, amt):
    uid = message.from_user.id
    receipt_number = message.text
    kb = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("قبول ✅", callback_data=f"adm_appr_{uid}_{amt}"),
        types.InlineKeyboardButton("رفض ❌", callback_data=f"adm_reje_{uid}")
    )
    bot.send_message(uid, "⏳ تم إرسال الطلب للإدارة.")
    for admin in ADMIN_IDS:
        try: bot.send_message(admin, f"🔔 **طلب شحن جديد:**\n👤 المستخدم: `{uid}`\n💰 المبلغ: {amt:g} ل.س\n🧾 العملية: {receipt_number}", parse_mode="Markdown", reply_markup=kb)
        except: pass

if __name__ == '__main__':
    print("شيتو بوت جاهز مع نظام الـ API الأوتوماتيكي للشحن الفوري...")
    bot.infinity_polling(skip_pending=True)