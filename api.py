from flask import Flask, request, jsonify, redirect
from database import (
    init_database,
    create_link_session,
    get_link_session,
    mark_link_used,
    save_link
)
import secrets
import os
import requests
from urllib.parse import urlencode
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# تشغيل قاعدة البيانات
init_database()

# بيانات Discord OAuth2
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
DISCORD_REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI")


# الصفحة الرئيسية
@app.route("/")
def home():
    return "Respect City API is working!"


# ==================================================
# إنشاء رابط ربط جديد
# ==================================================

@app.route("/link/create", methods=["POST"])
def create_link():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "No data received"
        }), 400

    roblox_user_id = data.get("roblox_user_id")
    roblox_username = data.get("roblox_username")

    if not roblox_user_id or not roblox_username:
        return jsonify({
            "success": False,
            "message": "Missing Roblox data"
        }), 400

    # إنشاء رمز فريد
    link_token = secrets.token_urlsafe(32)

    # حفظ جلسة الربط
    create_link_session(
        link_token,
        roblox_user_id,
        roblox_username
    )

    # إنشاء الرابط
    link = f"http://127.0.0.1:5000/link/{link_token}"

    return jsonify({
        "success": True,
        "link": link
    })


# ==================================================
# صفحة الربط
# ==================================================

@app.route("/link/<link_token>")
def link_page(link_token):

    # البحث عن جلسة الربط
    session = get_link_session(link_token)

    if not session:
        return """
        <h1>❌ رابط غير صالح</h1>
        <p>رابط الربط غير موجود.</p>
        """

    roblox_user_id, roblox_username, used = session

    # التأكد أن الرابط لم يستخدم
    if used:
        return """
        <h1>⚠️ الرابط مستخدم</h1>
        <p>تم استخدام رابط الربط هذا مسبقًا.</p>
        """

    # إنشاء رابط Discord OAuth2
    params = {
        "client_id": DISCORD_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": DISCORD_REDIRECT_URI,
        "scope": "identify",
        "state": link_token
    }

    discord_login_url = (
        "https://discord.com/oauth2/authorize?"
        + urlencode(params)
    )

    return f"""
    <!DOCTYPE html>

    <html lang="ar" dir="rtl">

    <head>

        <meta charset="UTF-8">

        <title>
            Respect City - ربط الحساب
        </title>

    </head>

    <body style="
        font-family: Arial;
        text-align: center;
        padding-top: 100px;
    ">

        <h1>
            『𝐑𝐄𝐒𝐏𝐄𝐂𝐓 𝐂𝐈𝐓𝐘』
        </h1>

        <h2>
            🔗 ربط حساب Roblox مع Discord
        </h2>

        <p>
            حساب Roblox:
            <strong>{roblox_username}</strong>
        </p>

        <br>

        <a href="{discord_login_url}">

            <button style="
                padding: 15px 35px;
                font-size: 18px;
                cursor: pointer;
            ">

                🔵 تسجيل الدخول بحساب Discord

            </button>

        </a>

    </body>

    </html>
    """


# ==================================================
# Discord يرجع المستخدم إلى هنا
# ==================================================

@app.route("/callback")
def callback():

    # الحصول على Code
    code = request.args.get("code")

    # الحصول على رمز جلسة Roblox
    link_token = request.args.get("state")

    if not code:
        return """
        <h1>❌ فشل تسجيل الدخول</h1>
        <p>لم يتم الحصول على Code من Discord.</p>
        """

    if not link_token:
        return """
        <h1>❌ فشل الربط</h1>
        <p>لم يتم العثور على جلسة الربط.</p>
        """


    # البحث عن جلسة Roblox
    session = get_link_session(link_token)

    if not session:
        return """
        <h1>❌ جلسة غير صالحة</h1>
        <p>جلسة الربط غير موجودة.</p>
        """

    roblox_user_id, roblox_username, used = session


    # التأكد من أن الجلسة لم تستخدم
    if used:
        return """
        <h1>⚠️ جلسة مستخدمة</h1>
        <p>تم استخدام رابط الربط هذا مسبقًا.</p>
        """


    # ==================================================
    # تحويل Code إلى Access Token
    # ==================================================

    token_response = requests.post(

        "https://discord.com/api/oauth2/token",

        data={

            "client_id":
                DISCORD_CLIENT_ID,

            "client_secret":
                DISCORD_CLIENT_SECRET,

            "grant_type":
                "authorization_code",

            "code":
                code,

            "redirect_uri":
                DISCORD_REDIRECT_URI

        },

        headers={

            "Content-Type":
                "application/x-www-form-urlencoded"

        }

    )


    if token_response.status_code != 200:

        return """
        <h1>❌ فشل تسجيل الدخول</h1>
        <p>حدث خطأ أثناء التواصل مع Discord.</p>
        """


    token_data = token_response.json()

    access_token = token_data.get(
        "access_token"
    )


    if not access_token:

        return """
        <h1>❌ خطأ</h1>
        <p>لم يتم الحصول على Access Token.</p>
        """


    # ==================================================
    # الحصول على بيانات Discord
    # ==================================================

    user_response = requests.get(

        "https://discord.com/api/users/@me",

        headers={

            "Authorization":
                f"Bearer {access_token}"

        }

    )


    if user_response.status_code != 200:

        return """
        <h1>❌ خطأ</h1>
        <p>لم نستطع الحصول على معلومات حساب Discord.</p>
        """


    discord_user = user_response.json()


    discord_user_id = discord_user.get(
        "id"
    )

    discord_username = discord_user.get(
        "username"
    )


    # ==================================================
    # حفظ الربط
    # ==================================================

    save_link(

        roblox_user_id,

        discord_user_id,

        roblox_username

    )


    # تحديد أن الرابط تم استخدامه
    mark_link_used(
        link_token
    )


    # ==================================================
    # صفحة نجاح الربط
    # ==================================================

    return f"""
    <!DOCTYPE html>

    <html lang="ar" dir="rtl">

    <head>

        <meta charset="UTF-8">

        <title>
            تم الربط بنجاح
        </title>

    </head>


    <body style="
        font-family: Arial;
        text-align: center;
        padding-top: 100px;
    ">


        <h1>
            ✅ تم الربط بنجاح
        </h1>


        <h2>
            『𝐑𝐄𝐒𝐏𝐄𝐂𝐓 𝐂𝐈𝐓𝐘』
        </h2>


        <p>
            حساب Roblox:
        </p>

        <strong>
            {roblox_username}
        </strong>


        <p>
            تم ربط حساب Roblox الخاص بك بحساب Discord.
        </p>


        <p>
            Discord:
            <strong>
                {discord_username}
            </strong>
        </p>


        <br>


        <p>
            يمكنك الآن إغلاق هذه الصفحة.
        </p>


    </body>

    </html>
    """


# ==================================================
# تشغيل السيرفر
# ==================================================

if __name__ == "__main__":

    app.run(

        host="0.0.0.0",

        port=5000,

        debug=True

    )