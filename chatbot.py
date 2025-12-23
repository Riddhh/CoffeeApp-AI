from flask import Blueprint, request, jsonify
import json, os, re, random

chat_bp = Blueprint("chat_bp", __name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# -------------------- Load JSON helpers --------------------

def load_json(rel_path: str, default=None):
    try:
        with open(os.path.join(BASE_DIR, rel_path), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default if default is not None else {}

DATA_MENU = load_json("dataset/menu.json", {})
DATA_FAQ  = load_json("dataset/faq.json", {})
DATA_APP  = load_json("dataset/app_faq.json", {"app": {}, "faqs": []})

PRODUCTS = DATA_MENU.get("products", [])
FAQS     = DATA_FAQ.get("faqs", [])
APP_FAQS = DATA_APP.get("faqs", [])
APP_INFO = DATA_APP.get("app", {})

# -------------------- Text utils --------------------

STOPWORDS = {
    "a","an","the","and","or","to","of","in","on","for","with","at","by","from",
    "is","are","was","were","be","been","being","do","does","did","i","me","my",
    "you","your","we","our","they","their","it","this","that","these","those",
    "how","what","when","where","why","can","could","would","should","please",
    "app","application"
}

def normalize_spaces(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())

def tokenize(text: str):
    words = re.findall(r"[a-zA-Z]+", (text or "").lower())
    return [w for w in words if w and w not in STOPWORDS]

def money(x):
    try:
        return f"{float(x):.2f}"
    except:
        return str(x)

def pick(*options):
    return random.choice(options)

# -------------------- Synonyms --------------------

SYNONYMS = {
    "ice": "iced",
    "cappuccino": "cappucino",
    "green tea": "matcha",
    "greentea": "matcha",
}

def normalize_user_text(text: str) -> str:
    t = normalize_spaces(text)
    for k, v in SYNONYMS.items():
        t = t.replace(k, v)
    return t

# -------------------- Matching logic --------------------

def best_product_match(user_msg: str):
    user = normalize_user_text(user_msg)
    msg_words = set(tokenize(user))
    if not msg_words:
        return None

    best, best_score = None, 0

    for p in PRODUCTS:
        name = normalize_user_text(p.get("name", ""))
        name_words = set(tokenize(name))
        if not name_words:
            continue

        score = len(msg_words & name_words)

        if name and name in user:
            score += 4

        if score > best_score:
            best_score, best = score, p

    return best if best_score >= 2 else None

def top_products_by_category(category, limit=3):
    return [p for p in PRODUCTS if p.get("category") == category][:limit]

def app_faq_match(user_msg: str):
    u = normalize_user_text(user_msg)
    for f in APP_FAQS:
        for tag in f.get("tags", []):
            if normalize_spaces(tag) in u:
                return f.get("answer")
    return None

def faq_match(user_msg: str):
    u = normalize_user_text(user_msg)
    words = set(tokenize(u))
    best, score = None, 0

    for f in FAQS:
        q_words = set(tokenize(f.get("question","")))
        s = len(words & q_words)
        if s > score:
            score, best = s, f

    return best.get("answer") if best and score >= 2 else None

# -------------------- Replies --------------------

def product_details(p):
    return f"{p['name']} is ${money(p['price'])}. {p.get('description','')}"

def recommend(category):
    items = top_products_by_category(category)
    if not items:
        return f"I don’t see any {category} items right now 😅"

    lines = "\n".join([f"• {p['name']} — ${money(p['price'])}" for p in items])
    return f"Here are some good {category} picks 😄\n{lines}"

# -------------------- Chat endpoint --------------------

@chat_bp.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    msg_raw = (data.get("message") or "").strip()
    msg = normalize_user_text(msg_raw)

    if not msg_raw:
        return jsonify({"reply": "Type something 🙂 Try: “what is this app”, “cold drink”, or “How much is Iced Latte?”"}), 400

    # Greeting
    if msg in {"hi","hello","hey","yo"}:
        return jsonify({"reply": "Hey 😄 I’m your Morning Roast assistant. What can I help you with today?"})

    # App help FIRST
    ans = app_faq_match(msg_raw)
    if ans:
        return jsonify({"reply": ans})

    # Recommendations
    if "cold" in msg:
        return jsonify({"reply": recommend("cold")})
    if "hot" in msg:
        return jsonify({"reply": recommend("hot")})
    if "frappe" in msg:
        return jsonify({"reply": recommend("frappe")})
    if "cake" in msg:
        return jsonify({"reply": recommend("cake")})

    # Price
    if "how much" in msg or "price" in msg:
        p = best_product_match(msg_raw)
        if p:
            return jsonify({"reply": product_details(p)})
        return jsonify({"reply": "Which drink? Example: How much is Iced Latte?"})

    # Product info
    p = best_product_match(msg_raw)
    if p:
        return jsonify({"reply": product_details(p)})

    # Old FAQ fallback
    ans2 = faq_match(msg_raw)
    if ans2:
        return jsonify({"reply": ans2})

    return jsonify({"reply": "I can help with menu, ordering, top up, scan, or drink prices 🙂"})
