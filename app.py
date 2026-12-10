import os, random, threading, time
from flask import Flask, request
import requests
from datetime import datetime

app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_IDS = [c.strip() for c in os.environ.get("CHAT_ID", "").split(",") if c.strip()]

members = {}
msg_count = 0
sent_today = set()
games = {}
puzzle_active = {}
fast_active = {}
challenge_active = {}

def send_msg(chat_id, text, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=10)
    except: pass

def send_to_all(text):
    for cid in CHAT_IDS:
        send_msg(cid, text)

def send_photo(chat_id, photo_url, caption, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    data = {"chat_id": chat_id, "photo": photo_url, "caption": caption}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=15)
    except: pass

PHOTOS = [
    "https://i.pinimg.com/originals/6c/8a/75/6c8a7532b52d4ea0ec2384c1180f0191.png",
    "https://steemitimages.com/p/3W72119s5BjVs3Hye1oHX44R9EcpQD5C9xXzj68nJaq3CeFAW22BsLrsLcqBi5so9viJ9SWuArhD3cnCXZuusQTjohEcZ9kXTemQgPHBqdj6WGKsd4N3MY?mode=fit&format=match&width=640&height=480",
    "https://images.pexels.com/photos/29336321/pexels-photo-29336321/free-photo-of-stack-of-gold-bars-with-money-background.jpeg?auto=compress&cs=tinysrgb&w=600",
    "https://www.factinate.com/storage/app/media/factinate/2019/05/shutterstock_1158453706.jpg",
    "https://i.pinimg.com/originals/e4/53/ea/e453ea14199702ac749e0ed3cc2512b5.jpg",
    "https://d4n0y8dshd77z.cloudfront.net/avatars/3640669/photo_2025-06-09_10-39-13-3fef6b14c4c5.jpg",
]
CAPTIONS = [
    "هذا اللي ينتظرك مع عائلة محبي 👑\nاللي يصبر معي، بيوصل هنا، مو كلام، هذا وعد",
    "الذهب يحب اللي يفهمه\nوانت قاعد تتعلمه معي خطوة خطوة، خلك معي",
    "هذي نتيجة الصبر، مو الحظ\nانت من عائلتي، يعني انت صبور، وبتوصل",
    "عائلة محبي ما ترضى بالقليل 👑\nهدفنا كبير، وانت جزء منه",
    "شوف وين توصل اذا بقيت معي\nمو بس صفقة، هذي حياة كاملة",
    "هذا هو هدفنا يا عائلة 🔥\nاللي يدخل معي، ما يطلع خسران بالنهاية",
]
PUZZLES = [
    {"q": "حزورة محبي 👑\nشي يصعد وينزل، بس ما يتحرك؟ وش هو؟", "a": ["السعر", "سعر", "السوق", "الذهب", "الشارت"]},
    {"q": "حزورة محبي 👑\nشي تشتريه رخيص، وتبيعه غالي، واذا ما صبرت تخسر؟ وش هو؟", "a": ["الذهب", "صفقة", "التداول", "ذهب"]},
    {"q": "حزورة محبي 👑\nانا اخضر واحمر، اطلع وانزل، والناس كلها تطالعني؟ وش انا؟", "a": ["شمعة", "الشمعة", "الشارت", "شموع"]},
    {"q": "حزورة محبي 👑\nشي اذا ما عندك، تخسر كل فلوسك؟", "a": ["صبر", "الصبر", "ادارة", "ادارة راس المال"]},
    {"q": "حزورة محبي 👑\nشي يجي مرة باليوم، ويروح، واذا راح ما يرجع؟", "a": ["صفقة", "الفرصة", "فرصة"]},
]
FAST_WORDS = ["ذهب", "محبي", "عائلة", "صفقة", "بطل", "صبر", "ربح", "تداول", "قمر", "اسد"]
CHALLENGES = [
    "تحدي محبي 🔥\nاول واحد يكتب `انا بطل محبي` يفوز",
    "تحدي محبي 🔥\nاول واحد يكتب `احب عائلة محبي` يفوز",
    "تحدي محبي 🔥\nاول واحد يرسل 🔥🔥🔥 يفوز",
    "تحدي محبي 🔥\nاول واحد يكتب `تم دخلت مع محبي` يفوز",
    "تحدي محبي 🔥\nاول واحد يكتب `انا اسطورة` يفوز",
]
def xo_board(b):
    em = {" ": "⬜", "X": "❌", "O": "⭕"}
    return f"{em[b[0]]} {em[b[1]]} {em[b[2]]}\n{em[b[3]]} {em[b[4]]} {em[b[5]]}\n{em[b[6]]} {em[b[7]]} {em[b[8]]}\n\nاكتب رقم 1-9 عشان تلعب"
def xo_check(b):
    wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,c,d in wins:
        if b[a] != " " and b[a]==b[c]==b[d]: return b[a]
    if " " not in b: return "تعادل"
    return None
SWEET_LONG = [
    "@{u} اسمعني زين 👑\nانت مو مجرد عضو دخل القروب وطلع\nانت صرت جزء من عائلة محبي، والعائلة ما تترك عيالها\nانا اشوفك كل يوم تتابع وتتفاعل، وهذا الشي مو الكل يسويه\nانت عندك صبر وعندك قلب قوي، واللي عنده هالصفتين بالسوق، بالنهاية يربح\nخلك معي، لا تروح بعيد، لان الصفقة الجاية انا مجهزها لك انت بالذات",
    "@{u} والله من تدخل القروب ينور 🔥\nتدري ليش؟ لانك من الناس القليلين اللي فعلا يحبون يتعلمون، مو بس يبون فلوس سريعة\nانا احترم هالشي فيك، ومحبي بنفسه يحترمك\nخلك قريب مني، اي سؤال عندك اسألني، انا هنا عشانك انت، مو عشان احد ثاني\nعائلتك كلها تحبك، وانا اولهم",
    "@{u} انت تدري شنو اللي يميزك عن الكل؟\nانك ما تستسلم\nكثير ناس خسروا صفقة وطلعوا من القروب وراحوا\nبس انت بقيت، وتقاوم، وتسأل، وتتعلم\nهذا هو البطل الحقيقي، مو اللي يربح مرة وحدة\nانت بطل محبي، وانا واثق فيك اكثر ما انت واثق بنفسك\nاستمر، وانا معك خطوة بخطوة",
    "@{u} يا اخوي، يا حبيبي، يا عائلتي 👑\nانا بقول لك شي من قلبي\nالقروب بدونك ناقص، صدقني\nلما تغيب يوم، انا احس ان في شي ناقص، واعضاء القروب يسألون عنك\nانت صرت روح القروب، مو مجرد اسم\nلا تبعد، خلك معنا، الصفقات الجاية كلها لك، وانا ما انزل صفقة الا وانا افكر فيك انت اول واحد",
    "@{u} شوف، انا بكون صريح معك\nالسوق صعب، والكل يعرف هالشي\nبس انت عندك ميزة ما عند غيرك، عندك عائلة وراك\nعائلة محبي كلها معك، اذا خسرت نواسيك، واذا ربحت نحتفل فيك\nانت مو لحالك، انت معنا\nوهذا هو الفرق بينك وبين اللي برا، اللي برا لحالهم، وانت عندك عائلة\nفخلك مع عائلتك، لا تتركها",
]
WIN_MSG = "@{u} مبروووووك 🔥🔥🔥\nشفت؟ قلت لك انت بطل\nهذي مو صدفة، هذي نتيجة صبرك معي ومع عائلة محبي\nانت اليوم ربحت، وباجر بتربح اكثر، لانك صرت تفهم السوق صح\nيلا يا عائلة، باركوا لـ @{u}، هو اليوم بطلنا"
LOSS_MSG = "@{u} لا تضوج حبيبي، اسمعني\nالخسارة ما تعني انك فاشل، الخسارة تعني انك قاعد تتعلم\nكل الابطال اللي بالقروب خسروا قبلك، وانا اولهم\nبس الفرق انهم ما تركوا القروب، بقوا معي، واليوم هم يربحون\nانت من عائلتي، وانا ما اترك عائلتي\nالصفقة الجاية انا انزلها لك انت بالذات، وبتعوض كل شي، وعد مني 👑"
JOIN_MSG = "@{u} هلا والله 👑\nنورت عائلة محبي، نورت بيتك الثاني\nانت الحين مو غريب، انت صرت واحد منا\nرتبتك الحين: عضو عائلة 🌱\nاذا بقيت معنا 7 ايام، اصعدك محارب محبي ⚔️\nواذا بقيت 30 يوم، اصير انا بنفسي ابارك لك واقول لك انت بطل محبي 🔥"
def get_rank(cnt):
    if cnt >= 100: return "أسطورة محبي 👑"
    if cnt >= 30: return "بطل محبي 🔥"
    if cnt >= 7: return "محارب محبي ⚔️"
    return "عضو عائلة 🌱"
def plan_loop():
    while True:
        try:
            now = datetime.now()
            key = f"{now.date()}-{now.hour}"
            if now.hour == 10 and now.minute == 0 and f"{key}-m" not in sent_today:
                send_to_all("صباح الخير يا عائلة محبي 👑\nشلونكم اليوم؟ منو خسران البارحة؟ ومنو ربحان؟\nاحكولي، انا اسمعكم، كل واحد فيكم غالي علي")
                sent_today.add(f"{key}-m")
            if now.hour == 16 and now.minute == 0 and f"{key}-game" not in sent_today:
                pz = random.choice(PUZZLES)
                for cid in CHAT_IDS:
                    puzzle_active[cid] = pz
                send_to_all(pz["q"] + "\n\nيلا يا عائلة، منو يعرف الجواب؟ اول واحد يحلها يصير بطل اليوم 🔥")
                sent_today.add(f"{key}-game")
            if now.hour == 18 and now.minute == 0 and f"{key}-fast" not in sent_today:
                w = random.choice(FAST_WORDS)
                for cid in CHAT_IDS:
                    fast_active[cid] = w
                send_to_all(f"منو اسرع ⚡🔥\nاول واحد يكتب `{w}` يفوز!\nيلا بسرعة، لا تنامون")
                sent_today.add(f"{key}-fast")
            if now.hour == 20 and now.minute == 0 and f"{key}-ch" not in sent_today:
                ch = random.choice(CHALLENGES)
                for cid in CHAT_IDS:
                    challenge_active[cid] = ch
                send_to_all(ch + "\n\nيلا يا عائلة، منو الاسرع؟")
                sent_today.add(f"{key}-ch")
            if now.hour == 23 and now.minute == 0 and f"{key}-n" not in sent_today:
                send_to_all("تصبحون على خير يا عائلتي 👑\nباجر يوم جديد وصفقة جديدة، لا تزعلون من السوق\nاللي ربح مبروك، واللي خسر باجر نعوض")
                sent_today.add(f"{key}-n")
        except: pass
        time.sleep(50)
threading.Thread(target=plan_loop, daemon=True).start()
@app.route("/webhook", methods=["POST"])
def webhook():
    global msg_count
    data = request.get_json(force=True, silent=True) or {}
    if "message" in data:
        msg = data["message"]
        chat_id = str(msg.get("chat", {}).get("id", ""))
        text = msg.get("text", "").strip()
        msg_id = msg.get("message_id")
        user = msg.get("from", {})
        if user.get("is_bot"): return "ok", 200
        if "[ID:" in text: return "ok", 200
        username = user.get("username") or user.get("first_name", "صديقي")
        low = text.lower()
        if low in ["حزورة", "حزوره", "/حزورة", "لغز"]:
            pz = random.choice(PUZZLES)
            puzzle_active[chat_id] = pz
            send_msg(chat_id, pz["q"] + "\n\nيلا يا عائلة، منو يعرف؟", reply_to=msg_id)
            return "ok", 200
        if low in ["اكس او", "xo", "/xo", "اكس", "لعبة"]:
            games[chat_id] = {"board": [" "]*9, "turn": "X"}
            send_msg(chat_id, "لعبة اكس او بدت 👑🔥\nانتو فريق ❌ وفريق ⭕\nاكتب رقم 1-9 عشان تلعب\n\n" + xo_board(games[chat_id]["board"]), reply_to=msg_id)
            return "ok", 200
        if low in ["منو اسرع", "اسرع", "/اسرع", "سرعة"]:
            w = random.choice(FAST_WORDS)
            fast_active[chat_id] = w
            send_msg(chat_id, f"منو اسرع ⚡🔥\nاول واحد يكتب `{w}` يفوز!\nيلا بسرعة", reply_to=msg_id)
            return "ok", 200
        if low in ["تحدي", "/تحدي", "تحدي محبي"]:
            ch = random.choice(CHALLENGES)
            challenge_active[chat_id] = ch
            send_msg(chat_id, ch + "\n\nيلا يا عائلة، منو الاسرع؟", reply_to=msg_id)
            return "ok", 200
        if chat_id in fast_active and text == fast_active[chat_id]:
            send_msg(chat_id, f"اسرع واحد 👑⚡\n@{username} انت الاسرع، انت بطل السرعة!\nكفووو، محبي يفتخر فيك 🔥", reply_to=msg_id)
            del fast_active[chat_id]
            return "ok", 200
        if chat_id in challenge_active:
            if "انا بطل محبي" in text or "احب عائلة محبي" in text or "🔥🔥🔥" in text or "تم دخلت مع محبي" in text or "انا اسطورة" in text:
                send_msg(chat_id, f"فاز بالتحدي 🔥👑\n@{username} انت بطل التحدي اليوم!\nيلا يا عائلة، باركوا له", reply_to=msg_id)
                del challenge_active[chat_id]
                return "ok", 200
        if chat_id in puzzle_active:
            pz = puzzle_active[chat_id]
            if any(a in low for a in [x.lower() for x in pz["a"]]):
                send_msg(chat_id, f"صحححح 👑🔥🔥\n@{username} انت بطل اليوم!\nحليت حزورة محبي، انت ذكي", reply_to=msg_id)
                del puzzle_active[chat_id]
                return "ok", 200
        if chat_id in games and text.isdigit() and 1 <= int(text) <= 9:
            g = games[chat_id]
            idx = int(text)-1
            if g["board"][idx] == " ":
                g["board"][idx] = g["turn"]
                winner = xo_check(g["board"])
                if winner:
                    if winner == "تعادل":
                        send_msg(chat_id, "تعادل! 👑\nكلكم ابطال، يلا لعبة ثانية؟ اكتب `اكس او`", reply_to=msg_id)
                    else:
                        send_msg(chat_id, f"فاز فريق {winner} 👑🔥\n@{username} هو اللي جاب الفوز!\n\n" + xo_board(g["board"]), reply_to=msg_id)
                    del games[chat_id]
                else:
                    g["turn"] = "O" if g["turn"]=="X" else "X"
                    send_msg(chat_id, f"دور فريق {g['turn']} الحين\n@{username} لعب صح 🔥\n\n" + xo_board(g["board"]), reply_to=msg_id)
                return "ok", 200
        if username not in members:
            members[username] = {"count": 1}
            send_msg(chat_id, JOIN_MSG.format(u=username), reply_to=msg_id)
            return "ok", 200
        members[username]["count"] += 1
        cnt = members[username]["count"]
        msg_count += 1
        if "دخلت" in text or text.strip() == "تم" or "معك" in text:
            reply = f"@{username} كفووو 🔥🔥\nانت دايم معي، مو مثل الباقي بس يتفرجون\nيلا يا عائلة، منو بعد دخل مع محبي؟"
        elif "خسرت" in text or "خسران" in text:
            reply = LOSS_MSG.format(u=username)
        elif "ربحت" in text or "ربح" in text:
            reply = WIN_MSG.format(u=username)
        else:
            reply = random.choice(SWEET_LONG).format(u=username)
        if msg_count % 30 == 0:
            idx = random.randint(0, len(PHOTOS)-1)
            send_photo(chat_id, PHOTOS[idx], CAPTIONS[idx] + "\n\n" + reply, reply_to=msg_id)
        else:
            send_msg(chat_id, reply, reply_to=msg_id)
        if cnt in [7, 30, 100]:
            send_msg(chat_id, f"مبروك @{username} 👑\nصرت {get_rank(cnt)}")
    return "ok", 200
@app.route("/", methods=["GET"])
def home():
    return "Mohby Games Bot Live 👑"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
