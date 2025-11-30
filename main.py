import sqlite3
import telebot
from telebot import types
import os
from datetime import datetime

# إعدادات البوت
BOT_TOKEN = "8557164745:AAHkC2tzK_peWxqGj_UqgzxyKX3psma0saM"
ADMIN_IDS = [8102741901]  # ضع هنا معرفات المشرفين

bot = telebot.TeleBot(BOT_TOKEN)

# إنشاء قاعدة البيانات
def init_db():
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        
        # جدول المستخدمين
        c.execute('''CREATE TABLE IF NOT EXISTS users
                     (user_id INTEGER PRIMARY KEY, 
                      username TEXT,
                      balance REAL DEFAULT 0,
                      terms_accepted BOOLEAN DEFAULT FALSE,
                      registration_date TEXT)''')
        
        # جدول معلومات الحساب
        c.execute('''CREATE TABLE IF NOT EXISTS user_info
                     (user_id INTEGER PRIMARY KEY,
                      full_name TEXT,
                      age INTEGER,
                      city TEXT,
                      account_key TEXT,
                      verification_word TEXT)''')
        
        # جدول طلبات الإيداع
        c.execute('''CREATE TABLE IF NOT EXISTS deposit_requests
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      user_id INTEGER,
                      amount REAL,
                      method TEXT,
                      proof_data TEXT,
                      file_id TEXT,
                      status TEXT DEFAULT 'pending',
                      request_date TEXT)''')
        
        conn.commit()
        conn.close()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization error: {e}")

init_db()

# دوال مساعدة للقاعدة البيانات
def get_user(user_id):
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = c.fetchone()
        conn.close()
        return user
    except Exception as e:
        print(f"Error getting user: {e}")
        return None

def add_user(user_id, username):
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        
        # التحقق مما إذا كان المستخدم موجودًا بالفعل
        c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        existing_user = c.fetchone()
        
        if not existing_user:
            c.execute("INSERT INTO users (user_id, username, registration_date, terms_accepted) VALUES (?, ?, ?, ?)", 
                      (user_id, username, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), False))
            print(f"✅ New user {user_id} added successfully")
        else:
            print(f"✅ User {user_id} already exists")
            
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"❌ Error adding user: {e}")

def update_balance(user_id, amount):
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error updating balance: {e}")

# تخزين مؤقت لطلبات الإيداع
temp_deposits = {}

# لوحة التحكم الرئيسية
def main_keyboard():
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    keyboard.add("➕ إضافة رصيد", "📊 معلومات الحساب")
    keyboard.add("📜 شروط الاستخدام")
    return keyboard

# لوحة المشرفين
def admin_keyboard():
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    keyboard.add("👥 إضافة معلومات المستخدمين")
    keyboard.add("💰 إضافة رصيد للمستخدمين", "💸 خصم الرصيد للمستخدمين")
    keyboard.add("📋 طلبات الإيداع", "🏠 الرجوع للقائمة الرئيسية")
    return keyboard

@bot.message_handler(commands=['start'])
def start_bot(message):
    try:
        user_id = message.from_user.id
        username = message.from_user.username or "No Username"
        
        print(f"🔄 Processing /start for user {user_id}")
        
        add_user(user_id, username)
        
        welcome_text = "اهلا بك في حساب التمويل للتداول بالذكاء الاصطناعي"
        
        # عرض لوحة المشرفين إذا كان المستخدم مشرفاً
        if user_id in ADMIN_IDS:
            bot.send_message(message.chat.id, "👨‍💼 لوحة تحكم المشرفين\n\n" + welcome_text, reply_markup=admin_keyboard())
        else:
            bot.send_message(message.chat.id, welcome_text, reply_markup=main_keyboard())
        
        print(f"✅ /start completed for user {user_id}")
    except Exception as e:
        print(f"❌ Error in /start: {e}")
        bot.send_message(message.chat.id, "حدث خطأ أثناء بدء البوت. يرجى المحاولة مرة أخرى.")

@bot.message_handler(func=lambda message: message.text == "🏠 الرجوع للقائمة الرئيسية")
def back_to_main(message):
    try:
        if message.from_user.id in ADMIN_IDS:
            bot.send_message(message.chat.id, "العودة للقائمة الرئيسية", reply_markup=admin_keyboard())
        else:
            bot.send_message(message.chat.id, "العودة للقائمة الرئيسية", reply_markup=main_keyboard())
    except Exception as e:
        print(f"Error in back_to_main: {e}")

@bot.message_handler(func=lambda message: message.text == "➕ إضافة رصيد")
def add_balance_menu(message):
    try:
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(
            types.InlineKeyboardButton("تحويل Asiacell", callback_data="deposit_asiacell"),
            types.InlineKeyboardButton("كارت Asiacell", callback_data="deposit_card")
        )
        bot.send_message(message.chat.id, "اختر طريقة الإيداع:", reply_markup=keyboard)
    except Exception as e:
        print(f"Error in add_balance: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('deposit_'))
def handle_deposit_method(call):
    try:
        method = call.data.split('_')[1]
        amounts = [10, 25, 40, 60] if method == "asiacell" else [10, 25, 40, 60, 100]
        
        keyboard = types.InlineKeyboardMarkup()
        for amount in amounts:
            keyboard.add(types.InlineKeyboardButton(f"{amount}$", callback_data=f"amount_{method}_{amount}"))
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"اختر المبلغ لـ {'تحويل Asiacell' if method == 'asiacell' else 'كارت Asiacell'}:",
            reply_markup=keyboard
        )
    except Exception as e:
        print(f"Error in handle_deposit_method: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('amount_'))
def handle_amount_selection(call):
    try:
        _, method, amount = call.data.split('_')
        amount = float(amount)
        
        user_id = call.from_user.id
        temp_deposits[user_id] = {'method': method, 'amount': amount}
        
        if method == "asiacell":
            text = f"""
📊 تحويل Asiacell
المبلغ: {amount}$

حول المبلغ إلى الرقم: 07704121345
مثال للتحويل: #07704121345*10000*123*

بعد التحويل:
1. أرسل رقم الهاتف الذي حولت منه
2. أرسل screenshot للتحويل
            """
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=text
            )
            bot.send_message(call.message.chat.id, "أرسل رقم الهاتف الذي حولت منه:")
            bot.register_next_step_handler(call.message, process_phone_number, user_id)
        else:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="أرسل صورة الكارت:"
            )
            bot.register_next_step_handler(call.message, process_card_photo, user_id)
    except Exception as e:
        print(f"Error in handle_amount_selection: {e}")

def process_phone_number(message, user_id):
    try:
        phone = message.text
        if user_id in temp_deposits:
            temp_deposits[user_id]['phone'] = phone
        msg = bot.send_message(message.chat.id, "أرسل screenshot للتحويل:")
        bot.register_next_step_handler(msg, process_screenshot, user_id)
    except Exception as e:
        print(f"Error in process_phone_number: {e}")

def process_screenshot(message, user_id):
    try:
        if message.content_type != 'photo':
            bot.send_message(message.chat.id, "يجب إرسال screenshot للتحويل")
            return
        
        file_id = message.photo[-1].file_id
        if user_id in temp_deposits:
            temp_deposits[user_id]['file_id'] = file_id
            proof_data = f"Phone: {temp_deposits[user_id].get('phone', 'N/A')}"
            temp_deposits[user_id]['proof_data'] = proof_data
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("✅ تأكيد", callback_data="confirm_deposit"))
        
        bot.send_message(message.chat.id, "تم استلام معلوماتك. اضغط تأكيد للموافقة:", reply_markup=keyboard)
    except Exception as e:
        print(f"Error in process_screenshot: {e}")

def process_card_photo(message, user_id):
    try:
        if message.content_type != 'photo':
            bot.send_message(message.chat.id, "يجب إرسال صورة الكارت")
            return
        
        file_id = message.photo[-1].file_id
        if user_id in temp_deposits:
            temp_deposits[user_id]['file_id'] = file_id
        
        msg = bot.send_message(message.chat.id, "أرسل الرقم الموجود على الكارت (14 رقم):")
        bot.register_next_step_handler(msg, process_card_number, user_id)
    except Exception as e:
        print(f"Error in process_card_photo: {e}")

def process_card_number(message, user_id):
    try:
        card_number = message.text
        if len(card_number) != 14 or not card_number.isdigit():
            bot.send_message(message.chat.id, "رقم الكارت يجب أن يكون 14 رقم")
            return
        
        if user_id in temp_deposits:
            temp_deposits[user_id]['card_number'] = card_number
            proof_data = f"Card: {card_number}"
            temp_deposits[user_id]['proof_data'] = proof_data
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("✅ تأكيد", callback_data="confirm_deposit"))
        
        bot.send_message(message.chat.id, "تم استلام معلوماتك. اضغط تأكيد للموافقة:", reply_markup=keyboard)
    except Exception as e:
        print(f"Error in process_card_number: {e}")

def save_deposit_request(user_id, amount, method, proof_data, file_id=None):
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("INSERT INTO deposit_requests (user_id, amount, method, proof_data, file_id, request_date) VALUES (?, ?, ?, ?, ?, ?)",
                  (user_id, amount, method, proof_data, file_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error saving deposit request: {e}")
        return False

@bot.callback_query_handler(func=lambda call: call.data == "confirm_deposit")
def confirm_deposit(call):
    try:
        user_id = call.from_user.id
        
        if user_id in temp_deposits:
            deposit_data = temp_deposits[user_id]
            amount = deposit_data['amount']
            method = deposit_data['method']
            proof_data = deposit_data.get('proof_data', '')
            file_id = deposit_data.get('file_id', '')
            
            # حفظ طلب الإيداع
            if save_deposit_request(user_id, amount, method, proof_data, file_id):
                # إرسال الطلب للمشرفين
                conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
                c = conn.cursor()
                c.execute("SELECT id, user_id, amount, method, proof_data, file_id, status, request_date FROM deposit_requests WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,))
                request = c.fetchone()
                conn.close()
                
                if request:
                    request_id, user_id, amount, method, proof_data, file_id, status, request_date = request
                    keyboard = types.InlineKeyboardMarkup()
                    keyboard.add(
                        types.InlineKeyboardButton("✅ قبول", callback_data=f"approve_{request_id}"),
                        types.InlineKeyboardButton("❌ رفض", callback_data=f"reject_{request_id}")
                    )
                    
                    # إرسال الصورة مع المعلومات إذا كانت موجودة
                    caption = f"📥 طلب إيداع جديد:\n\n👤 المستخدم: {user_id}\n💵 المبلغ: {amount}$\n📋 الطريقة: {method}\n📎 البيانات: {proof_data}\n⏰ الوقت: {request_date}"
                    
                    for admin_id in ADMIN_IDS:
                        try:
                            if file_id:
                                bot.send_photo(admin_id, file_id, caption=caption, reply_markup=keyboard)
                            else:
                                bot.send_message(admin_id, caption, reply_markup=keyboard)
                        except Exception as e:
                            print(f"Error sending to admin {admin_id}: {e}")
                
                # تنظيف البيانات المؤقتة
                if user_id in temp_deposits:
                    del temp_deposits[user_id]
            
        bot.send_message(call.message.chat.id, "تم إرسال طلبك للمشرفين. سيتم المراجعة قريباً.")
    except Exception as e:
        print(f"Error in confirm_deposit: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith(('approve_', 'reject_')))
def handle_admin_decision(call):
    try:
        action, request_id = call.data.split('_')
        request_id = int(request_id)
        
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        
        c.execute("SELECT user_id, amount FROM deposit_requests WHERE id = ?", (request_id,))
        request = c.fetchone()
        
        if request:
            user_id, amount = request
            
            if action == "approve":
                c.execute("UPDATE deposit_requests SET status = 'approved' WHERE id = ?", (request_id,))
                update_balance(user_id, amount)
                try:
                    bot.send_message(user_id, f"لقد تم الدفع المبلغ {amount}$ داخل الموقع")
                except:
                    pass
                
                # إرسال رسالة جديدة بدلاً من تحرير الرسالة القديمة
                bot.send_message(
                    call.message.chat.id,
                    f"✅ تم قبول طلب الإيداع للمستخدم {user_id}"
                )
            else:
                c.execute("UPDATE deposit_requests SET status = 'rejected' WHERE id = ?", (request_id,))
                try:
                    bot.send_message(user_id, "تم رفض الايداع من قبل المطورين.")
                except:
                    pass
                
                # إرسال رسالة جديدة بدلاً من تحرير الرسالة القديمة
                bot.send_message(
                    call.message.chat.id,
                    f"❌ تم رفض طلب الإيداع للمستخدم {user_id}"
                )
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error in handle_admin_decision: {e}")

@bot.message_handler(func=lambda message: message.text == "📊 معلومات الحساب")
def account_info(message):
    try:
        user_id = message.from_user.id
        
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        
        c.execute("SELECT balance, terms_accepted FROM users WHERE user_id = ?", (user_id,))
        user = c.fetchone()
        
        c.execute("SELECT full_name, age, city, account_key, verification_word FROM user_info WHERE user_id = ?", (user_id,))
        info = c.fetchone()
        
        if info:
            full_name, age, city, account_key, verification_word = info
            text = f"""
📊 معلومات حسابك:

👤 الاسم: {full_name}
🎂 العمر: {age}
🏙️ المحافظة: {city}
🔑 مفتاح الحساب: {account_key}
✅ كلمة التحقق: {verification_word}
💰 الرصيد: {user[0] if user else 0}$
📝 حالة الشروط: {'مقبول' if user and user[1] else 'غير مقبول'}
            """
        else:
            text = f"""
📊 معلومات حسابك الأساسية:

💰 الرصيد: {user[0] if user else 0}$
📝 حالة الشروط: {'مقبول' if user and user[1] else 'غير مقبول'}

لا توجد معلومات إضافية لحسابك بعد. يرجى الانتظار حتى يقوم المشرف بإضافة معلوماتك.
            """
        
        conn.close()
        bot.send_message(message.chat.id, text)
    except Exception as e:
        print(f"Error in account_info: {e}")

@bot.message_handler(func=lambda message: message.text == "📜 شروط الاستخدام")
def terms(message):
    try:
        terms_text = """
🔔 تنويهٌ هامّ

نرجو منكم الالتزام التام بالتعليمات الواردة في الرسالة المرسلة إليكم، فهي تتيح لكم فتح موقع التداول بشكل آمن.
وإنّ إعادة إرسال هذه الرسالة إلى شخصٍ آخر قد يعرّض حسابكم للسرقة، إذ يمكن لذلك الشخص فتح الموقع عبر رسالتكم وسحب أموالكم، وهذا يُعدّ خطراً كبيراً ⚠️

لذلك نرجو منكم اتباع الإرشادات الآتية:

1️⃣ احذر من مشاركة رابط الرسالة مع أيّ شخص كان.
2️⃣ ممنوع قطعاً القيام بأيّ تلاعب أو احتيال على المستخدمين الآخرين.
3️⃣ تابع تحديثات الموقع أولاً بأول لضمان سلامة حسابك.
4️⃣ احفظ معلومات حساب التمويل ولا تشاركها مع أي جهة.

📝 تنويه إضافي:
قد يتم تجميد بعض الحسابات في حال كانت المعلومات المدخلة خاطئة، لذا يرجى الانتباه والتحقق جيداً قبل الإرسال.

🌟شكرًا لكم…🌟
معكم فريق الدعم الفني 🤝💼.
        """
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("✅ تأكيد", callback_data="accept_terms"))
        
        bot.send_message(message.chat.id, terms_text, reply_markup=keyboard)
    except Exception as e:
        print(f"Error in terms: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "accept_terms")
def accept_terms(call):
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("UPDATE users SET terms_accepted = TRUE WHERE user_id = ?", (call.from_user.id,))
        conn.commit()
        conn.close()
        
        bot.send_message(call.message.chat.id, "انت الان حر في التداول وا الاستخدام.")
    except Exception as e:
        print(f"Error in accept_terms: {e}")

# نظام المشرفين - إضافة معلومات المستخدمين
@bot.message_handler(func=lambda message: message.from_user.id in ADMIN_IDS and message.text == "👥 إضافة معلومات المستخدمين")
def add_user_info(message):
    try:
        msg = bot.send_message(message.chat.id, "أرسل معرف المستخدم (User ID):")
        bot.register_next_step_handler(msg, process_user_id_for_info)
    except Exception as e:
        print(f"Error in add_user_info: {e}")

def process_user_id_for_info(message):
    try:
        user_id = int(message.text)
        msg = bot.send_message(message.chat.id, "أرسل الاسم الثلاثي للمستخدم:")
        bot.register_next_step_handler(msg, process_full_name, user_id)
    except ValueError:
        bot.send_message(message.chat.id, "معرف غير صحيح")
    except Exception as e:
        print(f"Error in process_user_id_for_info: {e}")

def process_full_name(message, user_id):
    try:
        full_name = message.text
        msg = bot.send_message(message.chat.id, "أرسل عمر المستخدم:")
        bot.register_next_step_handler(msg, process_age, user_id, full_name)
    except Exception as e:
        print(f"Error in process_full_name: {e}")

def process_age(message, user_id, full_name):
    try:
        age = int(message.text)
        msg = bot.send_message(message.chat.id, "أرسل محافظة المستخدم:")
        bot.register_next_step_handler(msg, process_city, user_id, full_name, age)
    except ValueError:
        bot.send_message(message.chat.id, "عمر غير صحيح")
    except Exception as e:
        print(f"Error in process_age: {e}")

def process_city(message, user_id, full_name, age):
    try:
        city = message.text
        msg = bot.send_message(message.chat.id, "أرسل الكود المخصص للمستخدم:")
        bot.register_next_step_handler(msg, process_account_key, user_id, full_name, age, city)
    except Exception as e:
        print(f"Error in process_city: {e}")

def process_account_key(message, user_id, full_name, age, city):
    try:
        account_key = message.text
        
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO user_info (user_id, full_name, age, city, account_key, verification_word) VALUES (?, ?, ?, ?, ?, ?)",
                  (user_id, full_name, age, city, account_key, "تم التحقق"))
        conn.commit()
        conn.close()
        
        # إرسال رسالة للمستخدم بإشعار تحديث المعلومات
        try:
            bot.send_message(user_id, "تم تحديث معلومات حسابك. يمكنك مراجعة المعلومات من خلال زر '📊 معلومات الحساب'")
        except:
            pass
        
        bot.send_message(message.chat.id, "✅ تم إضافة معلومات المستخدم بنجاح")
    except Exception as e:
        print(f"Error in process_account_key: {e}")

@bot.message_handler(func=lambda message: message.from_user.id in ADMIN_IDS and message.text == "💰 إضافة رصيد للمستخدمين")
def add_balance_to_user(message):
    try:
        msg = bot.send_message(message.chat.id, "أرسل معرف المستخدم:")
        bot.register_next_step_handler(msg, process_user_id_for_balance, "add")
    except Exception as e:
        print(f"Error in add_balance_to_user: {e}")

@bot.message_handler(func=lambda message: message.from_user.id in ADMIN_IDS and message.text == "💸 خصم الرصيد للمستخدمين")
def deduct_balance_from_user(message):
    try:
        msg = bot.send_message(message.chat.id, "أرسل معرف المستخدم:")
        bot.register_next_step_handler(msg, process_user_id_for_balance, "deduct")
    except Exception as e:
        print(f"Error in deduct_balance_from_user: {e}")

def process_user_id_for_balance(message, action):
    try:
        user_id = int(message.text)
        msg = bot.send_message(message.chat.id, "أرسل المبلغ:")
        bot.register_next_step_handler(msg, process_balance_amount, user_id, action)
    except ValueError:
        bot.send_message(message.chat.id, "معرف غير صحيح")
    except Exception as e:
        print(f"Error in process_user_id_for_balance: {e}")

def process_balance_amount(message, user_id, action):
    try:
        amount = float(message.text)
        if action == "deduct":
            amount = -amount
        
        update_balance(user_id, amount)
        action_text = "إضافة" if action == "add" else "خصم"
        bot.send_message(message.chat.id, f"✅ تم {action_text} {abs(amount)}$ للمستخدم {user_id}")
        
        # إرسال إشعار للمستخدم
        try:
            if action == "add":
                bot.send_message(user_id, f"تم إضافة {amount}$ إلى رصيدك من قبل المشرف")
            else:
                bot.send_message(user_id, f"تم خصم {abs(amount)}$ من رصيدك من قبل المشرف")
        except:
            pass
    except ValueError:
        bot.send_message(message.chat.id, "مبلغ غير صحيح")
    except Exception as e:
        print(f"Error in process_balance_amount: {e}")

@bot.message_handler(func=lambda message: message.from_user.id in ADMIN_IDS and message.text == "📋 طلبات الإيداع")
def show_deposit_requests(message):
    try:
        conn = sqlite3.connect('finance_bot.db', check_same_thread=False)
        c = conn.cursor()
        c.execute("SELECT id, user_id, amount, method, proof_data, file_id, status, request_date FROM deposit_requests WHERE status = 'pending' ORDER BY request_date DESC")
        requests = c.fetchall()
        conn.close()
        
        if not requests:
            bot.send_message(message.chat.id, "لا توجد طلبات إيداع pending")
            return
        
        for request in requests:
            request_id, user_id, amount, method, proof_data, file_id, status, request_date = request
            keyboard = types.InlineKeyboardMarkup()
            keyboard.add(
                types.InlineKeyboardButton("✅ قبول", callback_data=f"approve_{request_id}"),
                types.InlineKeyboardButton("❌ رفض", callback_data=f"reject_{request_id}")
            )
            
            # إرسال الصورة مع المعلومات إذا كانت موجودة
            caption = f"📥 طلب إيداع:\n\n🆔 ID: {request_id}\n👤 المستخدم: {user_id}\n💵 المبلغ: {amount}$\n📋 الطريقة: {method}\n📎 البيانات: {proof_data}\n⏰ الوقت: {request_date}"
            
            if file_id:
                bot.send_photo(message.chat.id, file_id, caption=caption, reply_markup=keyboard)
            else:
                bot.send_message(message.chat.id, caption, reply_markup=keyboard)
    except Exception as e:
        print(f"Error in show_deposit_requests: {e}")

if __name__ == "__main__":
    print("🤖 Bot is starting...")
    try:
        bot.polling(none_stop=True, interval=0, timeout=60)
    except Exception as e:
        print(f"❌ Bot polling error: {e}")