import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# تحميل المتغيرات من ملف .env
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

# إعداد الصلاحيات
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

# إنشاء البوت
bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


# عند تشغيل البوت
@bot.event
async def on_ready():
    print("=" * 40)
    print(f"✅ تم تشغيل البوت بنجاح")
    print(f"🤖 اسم البوت: {bot.user}")
    print(f"🆔 Bot ID: {bot.user.id}")
    print(f"🌐 عدد السيرفرات: {len(bot.guilds)}")
    print("🛡️ نظام فحص الرتب جاهز")
    print("=" * 40)


# أمر اختبار البوت
@bot.command()
async def ping(ctx):
    await ctx.send("🏓 Pong! البوت يعمل بشكل صحيح.")


# أمر فحص رتبة عضو
@bot.command()
async def checkrole(ctx, member: discord.Member, *, role_name):

    # البحث عن الرتبة
    role = discord.utils.find(
        lambda r: r.name.lower() == role_name.lower(),
        ctx.guild.roles
    )

    # إذا الرتبة غير موجودة
    if role is None:
        await ctx.send(
            f"❌ لم أجد رتبة باسم: `{role_name}`"
        )
        return

    # التحقق من الرتبة
    if role in member.roles:

        await ctx.send(
            f"✅ {member.mention} لديه رتبة **{role.name}**"
        )

    else:

        await ctx.send(
            f"❌ {member.mention} ليس لديه رتبة **{role.name}**"
        )


# تشغيل البوت
if not TOKEN:
    print("❌ خطأ: لم يتم العثور على DISCORD_TOKEN في ملف .env")
else:
    print("🔄 جاري تشغيل البوت...")
    bot.run(TOKEN)