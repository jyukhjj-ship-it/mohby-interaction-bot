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
quiz_active = {}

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
QUIZ = [
    {"q": "اختبار 1 👑\nاذا السعر كسر الدعم ونزل، وش تسوي؟\n\nأ) تشتري\nب) تبيع\nج) تنتظر", "a": "ب", "explain": "صح، كسر الدعم يعني الاتجاه نازل، نبيع"},
    {"q": "اختبار 2 👑\nاذا شفت شمعة خضرا طويلة بعد نزول قوي، وش معناها؟\n\nأ) المشترين رجعوا\nب) السوق بيقفل\nج) مافي شي", "a": "أ", "explain": "صح، الشمعة الخضرا الطويلة يعني المشترين دخلوا بقوة"},
    {"q": "اختبار 3 👑\nوين افضل مكان تحط الستوب؟\n\nأ) بنص الصفقة\nب) تحت الدعم شوي\nج) بدون ستوب", "a": "ب", "explain": "صح، الستوب دايم تحت الدعم"},
    {"q": "اختبار 4 👑\nاذا الترند صاعد، وش تسوي؟\n\nأ) تبيع\nب) تشتري من الدعم\nج) تنام", "a": "ب", "explain": "صح، الترند صاعد = نشتري من الدعم"},
    {"q": "اختبار 5 👑\nاذا خسرت صفقة، وش تسوي؟\n\nأ) تدخل صفقة اكبر تعوض\nب) تهدى وتشوف الغلط\nج) تترك التداول", "a": "ب", "explain": "صح، لا تنتقم من السوق، اهدى وتعلم"},
    {"q": "اختبار 6 👑\nالذهب طلع بقوة ووصل مقاومة قوية، وش تسوي؟\n\nأ) تشتري على طول\nب) تنتظر، اذا كسرها تشتري\nج) تبيع كل فلوسك", "a": "ب", "explain": "صح، المقاومة ممكن ترده، ننتظر الكسر"},
    {"q": "اختبار 7 👑\nوش هي الشمعة الحمرا؟\n\nأ) المشترين فازوا\nب) البايعين فازوا\nج) السوق نايم", "a": "ب", "explain": "صح، الحمرا يعني البايعين اقوى"},
    {"q": "اختبار 8 👑\nاذا السعر قاعد يسوي قمة اعلى من قمة، الترند شنو؟\n\nأ) نازل\nب) صاعد\nج) عرضي", "a": "ب", "explain": "صح، قمة اعلى = ترند صاعد"},
    {"q": "اختبار 9 👑\nكم نسبة المخاطرة الصح في الصفقة؟\n\nأ) كل فلوسك\nب) 1% - 2% من راس مالك\nج) نص فلوسك", "a": "ب", "explain": "صح، لا تخاطر اكثر من 2%"},
    {"q": "اختبار 10 👑\nالذهب نزل وصار عند دعم قوي وطلعت شمعة خضرا، وش تسوي؟\n\nأ) تبيع\nب) تشتري من الدعم\nج) تهرب", "a": "ب", "explain": "صح، الدعم + شمعة خضرا = اشارة شراء"},
    {"q": "اختبار 11 👑\nوش معنى دعم؟\n\nأ) مكان السعر يوقف عنده ويرجع يصعد\nب) مكان السعر يطير\nج) اسم بوت", "a": "أ", "explain": "صح، الدعم هو الارضية"},
    {"q": "اختبار 12 👑\nوش معنى مقاومة؟\n\nأ) مكان السعر يوقف عنده ويرجع ينزل\nب) مكان السعر ينام فيه\nج) مكان تشتري فيه", "a": "أ", "explain": "صح، المقاومة هي السقف"},
    {"q": "اختبار 13 👑\nجاك خبر قوي على الدولار والذهب بدا ينزل، وش تسوي؟\n\nأ) تشتري على طول\nب) تنتظر يهدى السوق بعدين تحلل\nج) تدخل بدون تحليل", "a": "ب", "explain": "صح، وقت الاخبار السوق مجنون، ننتظر"},
    {"q": "اختبار 14 👑\nدخلت صفقة وربحت، وش احسن شي تسويه؟\n\nأ) تدخل صفقة ثانية بطمع\nب) تحمد ربك وتوقف وتحلل\nج) تضاعف اللوت", "a": "ب", "explain": "صح، الطمع يخسرك"},
    {"q": "اختبار 15 👑\nوش هو الترند العرضي؟\n\nأ) السعر يصعد وينزل بنفس المكان\nب) السعر يطير\nج) السعر ينام", "a": "أ", "explain": "صح، العرضي محصور بين دعم ومقاومة"},
    {"q": "اختبار 16 👑\nاذا السعر كسر المقاومة وصعد، وش صارت المقاومة؟\n\nأ) صارت دعم\nب) اختفت\nج) صارت مقاومة اقوى", "a": "أ", "explain": "صح، المقاومة المكسورة تصير دعم"},
    {"q": "اختبار 17 👑\nاذا الدعم انكسر ونزل السعر، وش صار الدعم؟\n\nأ) صار مقاومة\nب) صار دعم اقوى\nج) اختفى", "a": "أ", "explain": "صح، الدعم المكسور يصير مقاومة"},
    {"q": "اختبار 18 👑\nوش هو اللوت؟\n\nأ) حجم الصفقة\nب) اسم عملة\nج) اسم بوت", "a": "أ", "explain": "صح، اللوت هو حجم دخولك"},
    {"q": "اختبار 19 👑\nاذا راس مالك 1000 دولار، كم تخاطر بالصفقة؟\n\nأ) 1000 دولار\nب) 10 - 20 دولار\nج) 500 دولار", "a": "ب", "explain": "صح، 1-2% يعني 10-20 دولار"},
    {"q": "اختبار 20 👑\nوش هو الهدف TP؟\n\nأ) المكان اللي تطلع فيه بربح\nب) المكان اللي تدخل فيه\nج) المكان اللي تخسر فيه", "a": "أ", "explain": "صح، TP هو هدف الربح"},
    {"q": "اختبار 21 👑\nوش هو الستوب SL؟\n\nأ) المكان اللي تطلع فيه بخسارة صغيرة عشان تحمي نفسك\nب) المكان اللي تشتري فيه\nج) المكان اللي تبيع فيه بربح", "a": "أ", "explain": "صح، الستوب يحميك من خسارة كبيرة"},
    {"q": "اختبار 22 👑\nالذهب في ترند صاعد قوي، وانت بعت، وش الغلط؟\n\nأ) بعت عكس الترند\nب) ما في غلط\nج) الترند مو مهم", "a": "أ", "explain": "صح، لا تبيع عكس الترند الصاعد"},
    {"q": "اختبار 23 👑\nشفت ذيل شمعة طويل من تحت، وش معناه؟\n\nأ) البايعين حاولوا ينزلون والمشترين ردوه فوق\nب) السوق بيقفل\nج) مافي شي", "a": "أ", "explain": "صح، الذيل الطويل من تحت = المشترين اقوى"},
    {"q": "اختبار 24 👑\nشفت ذيل شمعة طويل من فوق، وش معناه؟\n\nأ) المشترين حاولوا يصعدون والبايعين ردوهم تحت\nب) السوق نايم\nج) الذهب بيطير", "a": "أ", "explain": "صح، الذيل من فوق = البايعين اقوى"},
    {"q": "اختبار 25 👑\nافضل وقت للتداول متى؟\n\nأ) وقت ما تكون نايم\nب) وقت ما يكون فيه سيولة وحركة واضحة\nج) اي وقت", "a": "ب", "explain": "صح، نتداول وقت السيولة والوضوح"},
    {"q": "اختبار 26 👑\nاذا عندك 3 خساير ورا بعض، وش تسوي؟\n\nأ) تكمل تداول وتعصب\nب) توقف اليوم وتراجع نفسك\nج) تدخل بلوت اكبر", "a": "ب", "explain": "صح، 3 خساير يعني وقف وراجع"},
    {"q": "اختبار 27 👑\nوش هو الشارت؟\n\nأ) الرسم اللي يبين حركة السعر\nب) اسم بوت\nج) اسم عملة", "a": "أ", "explain": "صح، الشارت هو رسم السعر"},
    {"q": "اختبار 28 👑\nاذا الذهب صاعد بقوة بدون تصحيح، وش تسوي؟\n\nأ) تشتري فوق\nب) تنتظر تصحيح ينزل للدعم بعدين تشتري\nج) تبيع كل شي", "a": "ب", "explain": "صح، لا تشتري فوق، انتظر التصحيح"},
    {"q": "اختبار 29 👑\nوش هو التصحيح؟\n\nأ) نزول صغير بعد صعود عشان يرجع يصعد\nب) خسارة\nج) انهيار", "a": "أ", "explain": "صح، التصحيح نزول صحي قبل تكملة الصعود"},
    {"q": "اختبار 30 👑\nاذا كسر السعر قاع سابق ونزل، شنو هذا؟\n\nأ) اشارة ضعف ونزول اكثر\nب) اشارة صعود\nج) مافي شي", "a": "أ", "explain": "صح، كسر القاع = ضعف"},
    {"q": "اختبار 31 👑\nاذا كسر السعر قمة سابقة وصعد، شنو هذا؟\n\nأ) اشارة قوة وصعود اكثر\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، كسر القمة = قوة"},
    {"q": "اختبار 32 👑\nوش اهم شي بالتداول؟\n\nأ) الحظ\nب) ادارة راس المال والصبر\nج) اللوت الكبير", "a": "ب", "explain": "صح، الادارة والصبر اهم من الحظ"},
    {"q": "اختبار 33 👑\nاذا محبي قال صفقة شراء من 2650 وستوب 2640، وين تدخل؟\n\nأ) تشتري من 2650\nب) تبيع من 2650\nج) تشتري من 2700", "a": "أ", "explain": "صح، ندخل مثل ما قال محبي"},
    {"q": "اختبار 34 👑\nاذا الهدف 2670 والستوب 2640، والدخول 2650، كم نسبة الربح للخسارة؟\n\nأ) 2 الى 1\nب) 1 الى 1\nج) 0", "a": "أ", "explain": "صح، ربح 20 وخسارة 10 = 2 الى 1"},
    {"q": "اختبار 35 👑\nاذا السعر وصل هدفك، وش تسوي؟\n\nأ) تطلع وتاخذ ربحك\nب) تطمع وتنتظر اكثر\nج) تزيد اللوت", "a": "أ", "explain": "صح، وصل الهدف = اطلع"},
    {"q": "اختبار 36 👑\nاذا السعر ضرب الستوب، وش تسوي؟\n\nأ) تدخل مرة ثانية انتقام\nب) تتقبل الخسارة وتراجع\nج) تسب السوق", "a": "ب", "explain": "صح، تقبل الخسارة وتعلم"},
    {"q": "اختبار 37 👑\nوش هو الفريم؟\n\nأ) الوقت اللي تمثله كل شمعة\nب) اسم صفقة\nج) اسم بوت", "a": "أ", "explain": "صح، الفريم هو مدة الشمعة"},
    {"q": "اختبار 38 👑\nاي فريم احسن للمبتدئ؟\n\nأ) 1 دقيقة\nب) ساعة و 4 ساعات\nج) ثانية", "a": "ب", "explain": "صح، المبتدئ يشتغل على ساعة و 4 ساعات اوضح"},
    {"q": "اختبار 39 👑\nاذا شفت شمعتين حمر ورا بعض، وش معناه؟\n\nأ) ضغط بيع\nب) ضغط شراء\nج) السوق واقف", "a": "أ", "explain": "صح، حمر ورا بعض = بيع"},
    {"q": "اختبار 40 👑\nاذا شفت شمعتين خضر ورا بعض، وش معناه؟\n\nأ) ضغط شراء\nب) ضغط بيع\nج) السوق واقف", "a": "أ", "explain": "صح، خضر ورا بعض = شراء"},
    {"q": "اختبار 41 👑\nالذهب قاعد يتداول بين 2650 و 2660 طول اليوم، هذا شنو؟\n\nأ) عرضي\nب) صاعد قوي\nج) نازل قوي", "a": "أ", "explain": "صح، محصور = عرضي"},
    {"q": "اختبار 42 👑\nفي العرضي، وش احسن خطة؟\n\nأ) تشتري من الدعم وتبيع من المقاومة\nب) تشتري من المقاومة\nج) تبيع من الدعم", "a": "أ", "explain": "صح، العرضي نشتري دعم ونبيع مقاومة"},
    {"q": "اختبار 43 👑\nاذا الدولار قوي، الذهب غالبا وش يصير؟\n\nأ) ينزل\nب) يصعد\nج) ينام", "a": "أ", "explain": "صح، غالبا الدولار القوي يضغط الذهب"},
    {"q": "اختبار 44 👑\nاذا الدولار ضعيف، الذهب غالبا؟\n\nأ) يصعد\nب) ينزل\nج) يختفي", "a": "أ", "explain": "صح، الدولار الضعيف يدعم صعود الذهب"},
    {"q": "اختبار 45 👑\nاذا دخلت صفقة ونسيت تحط ستوب، وش تسوي؟\n\nأ) تحط ستوب على طول او تطلع\nب) تخليها بدون ستوب\nج) تدعي", "a": "أ", "explain": "صح، لا تترك صفقة بدون ستوب"},
    {"q": "اختبار 46 👑\nوش هو القاع؟\n\nأ) اخفض سعر وصله السوق وارتد منه\nب) اعلى سعر\nج) سعر الدخول", "a": "أ", "explain": "صح، القاع هو اخفض نقطة"},
    {"q": "اختبار 47 👑\nوش هي القمة؟\n\nأ) اعلى سعر وصله السوق وارتد منه\nب) اخفض سعر\nج) سعر الخروج", "a": "أ", "explain": "صح، القمة هي اعلى نقطة"},
    {"q": "اختبار 48 👑\nاذا السعر سوى قاعين نفس المستوى وارتد، هذا شنو؟\n\nأ) دبل بوتوم، اشارة صعود\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، قاعين = دبل بوتوم صعود"},
    {"q": "اختبار 49 👑\nاذا السعر سوى قمتين نفس المستوى ونزل، هذا شنو؟\n\nأ) دبل توب، اشارة نزول\nب) اشارة صعود\nج) مافي شي", "a": "أ", "explain": "صح، قمتين = دبل توب نزول"},
    {"q": "اختبار 50 👑\nشنو اول خطوة قبل ما تدخل اي صفقة؟\n\nأ) تحلل الشارت وتشوف الترند والدعم والمقاومة\nب) تدخل على طول\nج) تسأل الناس", "a": "أ", "explain": "صح يا اسطورة، التحليل قبل الدخول دايم 👑"},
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
    "@{u} كفووو يا بطل 👑🔥",
    "@{u} عاش، انت من عائلتي ❤️",
    "@{u} احب روحك يا بطل 💪",
    "@{u} والله انك اسطورة 👑",
    "@{u} خلك معي، انت قوي 🔥",
    "@{u} نورت يا بطل ✨",
]
WIN_MSG = "@{u} مبروووك 🔥👑\nانت بطل، تستاهل!"
LOSS_MSG = "@{u} لا تضوج حبيبي ❤️\nالخسارة تعلم، والجاية بتعوض 👑"
JOIN_MSG = "@{u} هلا والله 👑\nنورت عائلة محبي ❤️\nرتبتك: عضو عائلة 🌱"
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
                send_to_all("صباح الخير يا عائلة محبي 👑\nشلونكم اليوم؟ منو خسران البارحة؟ ومنو ربحان؟")
                sent_today.add(f"{key}-m")
            if now.hour == 16 and now.minute == 0 and f"{key}-game" not in sent_today:
                pz = random.choice(PUZZLES)
                for cid in CHAT_IDS:
                    puzzle_active[cid] = pz
                send_to_all(pz["q"] + "\n\nيلا يا عائلة، منو يعرف الجواب؟ 🔥")
                sent_today.add(f"{key}-game")
            if now.hour == 18 and now.minute == 0 and f"{key}-fast" not in sent_today:
                w = random.choice(FAST_WORDS)
                for cid in CHAT_IDS:
                    fast_active[cid] = w
                send_to_all(f"منو اسرع ⚡🔥\nاول واحد يكتب `{w}` يفوز!")
                sent_today.add(f"{key}-fast")
            if now.hour == 20 and now.minute == 0 and f"{key}-ch" not in sent_today:
                ch = random.choice(CHALLENGES)
                for cid in CHAT_IDS:
                    challenge_active[cid] = ch
                send_to_all(ch + "\n\nيلا يا عائلة، منو الاسرع؟")
                sent_today.add(f"{key}-ch")
            if now.hour == 23 and now.minute == 0 and f"{key}-n" not in sent_today:
                send_to_all("تصبحون على خير يا عائلتي 👑\nباجر يوم جديد وصفقة جديدة ❤️")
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
        if low in ["اختبار", "اختبرني", "/اختبار", "تحليل", "درس"]:
            q = random.choice(QUIZ)
            quiz_active[chat_id] = q
            send_msg(chat_id, q["q"] + "\n\nاكتب أ أو ب أو ج", reply_to=msg_id)
            return "ok", 200
        if chat_id in quiz_active and low in ["أ", "ا", "ب", "ج"]:
            q = quiz_active[chat_id]
            ans = "أ" if low == "ا" else low
            if ans == q["a"]:
                send_msg(chat_id, f"صحححح 👑🔥\n@{username} انت فاهم التحليل!\n{q['explain']}", reply_to=msg_id)
            else:
                send_msg(chat_id, f"غلط يا بطل ❤️\n@{username} الجواب الصح هو: {q['a']}\n{q['explain']}\nلا تزعل، جرب اختبار ثاني، اكتب `اختبار`", reply_to=msg_id)
            del quiz_active[chat_id]
            return "ok", 200
        if chat_id in fast_active and text == fast_active[chat_id]:
            send_msg(chat_id, f"اسرع واحد 👑⚡\n@{username} انت الاسرع! كفووو 🔥", reply_to=msg_id)
            del fast_active[chat_id]
            return "ok", 200
        if chat_id in challenge_active:
            if "انا بطل محبي" in text or "احب عائلة محبي" in text or "🔥🔥🔥" in text or "تم دخلت مع محبي" in text or "انا اسطورة" in text:
                send_msg(chat_id, f"فاز بالتحدي 🔥👑\n@{username} انت بطل التحدي اليوم!", reply_to=msg_id)
                del challenge_active[chat_id]
                return "ok", 200
        if chat_id in puzzle_active:
            pz = puzzle_active[chat_id]
            if any(a in low for a in [x.lower() for x in pz["a"]]):
                send_msg(chat_id, f"صحححح 👑🔥\n@{username} انت بطل اليوم!", reply_to=msg_id)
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
            reply = f"@{username} كفووو 🔥\nانت دايم معي 👑"
            send_msg(chat_id, reply, reply_to=msg_id)
            return "ok", 200
        elif "خسرت" in text or "خسران" in text:
            send_msg(chat_id, LOSS_MSG.format(u=username), reply_to=msg_id)
            return "ok", 200
        elif "ربحت" in text or "ربح" in text:
            send_msg(chat_id, WIN_MSG.format(u=username), reply_to=msg_id)
            return "ok", 200
        if msg_count % 8 != 0:
            return "ok", 200
        reply = random.choice(SWEET_LONG).format(u=username)
        if msg_count % 40 == 0:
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
