"""Smart auto-reply engine: works fully offline (rules + Roman Urdu),
optionally enhanced by Gemini when GEMINI_API_KEY is set."""
import os, re, json, urllib.request
from .db import conn, rows, get_settings

def norm(s): return re.sub(r"\s+"," ",(s or "").lower().strip())
def has(text, words): return any(w in text for w in words)

def available_products():
    with conn() as c: return rows(c.execute("SELECT * FROM products WHERE available=1 ORDER BY category,name"))

def find_product(text):
    """Fuzzy product match by significant name tokens."""
    best, score = None, 0
    for p in available_products():
        tokens=[t for t in re.findall(r"[a-z]+",p["name"].lower()) if len(t)>2 and t not in ("half","pcs")]
        s=sum(1 for t in tokens if t in text)
        if s>score: best,score=p,s
    return best if score>=1 else None

def menu_text():
    s=get_settings(); lines=[f"🍽️ *{s['shop_name']} — Menu*",""]
    cat=None
    for p in available_products():
        if p["category"]!=cat: cat=p["category"]; lines.append(f"*{cat}*")
        lines.append(f"• {p['name']} — Rs. {p['price']}")
    lines += ["",f"🛵 Delivery: Rs. {s['delivery_fee']} ({s['delivery_time']})",
              "To order, just type e.g. *order 2 chicken biryani* 😊"]
    return "\n".join(lines)

def parse_qty(text):
    m=re.search(r"\b(\d{1,2})\b",text)
    if m: return max(1,min(50,int(m.group(1))))
    words={"one":1,"two":2,"three":3,"four":4,"five":5,"ek":1,"do":2,"teen":3,"char":4,"paanch":5}
    for w,n in words.items():
        if re.search(rf"\b{w}\b",text): return n
    return None

def create_order(name,address,product,qty,phone=""):
    s=get_settings(); fee=int(s.get("delivery_fee") or 0)
    items=[{"product_id":product["id"],"name":product["name"],"price":product["price"],"qty":qty}]
    total=product["price"]*qty+fee
    from datetime import datetime
    with conn() as c:
        cur=c.execute("INSERT INTO orders(customer_name,phone,address,items,total,delivery_fee,status,source,created_at) VALUES(?,?,?,?,?,?, 'New','WhatsApp',?)",
            (name,phone,address,json.dumps(items),total,fee,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        return cur.lastrowid,total,fee

def gemini_reply(message):
    key=os.environ.get("GEMINI_API_KEY","").strip()
    if not key: return None
    s=get_settings()
    prompt=(f"You are the WhatsApp assistant for {s['shop_name']} in Pakistan. Timings {s['timings']}, "
            f"location {s['location']}, delivery fee Rs.{s['delivery_fee']}. Menu: {menu_text()}\n"
            f"Reply briefly and helpfully in the customer's language (English/Roman Urdu). Customer: {message}")
    try:
        req=urllib.request.Request(
          f"https://generativelanguage.googleapis.com/v1beta/models/{os.environ.get('GEMINI_MODEL','gemini-2.0-flash')}:generateContent?key={key}",
          data=json.dumps({"contents":[{"parts":[{"text":prompt}]}]}).encode(),
          headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=10) as r:
            d=json.loads(r.read())
        return d["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None

def load_state(sid):
    with conn() as c:
        r=c.execute("SELECT state FROM chat_sessions WHERE session_id=?",(sid,)).fetchone()
    return json.loads(r["state"]) if r else {"stage":"idle"}

def save_state(sid,state):
    with conn() as c:
        c.execute("INSERT INTO chat_sessions(session_id,state) VALUES(?,?) ON CONFLICT(session_id) DO UPDATE SET state=excluded.state,updated_at=CURRENT_TIMESTAMP",
                  (sid,json.dumps(state)))

def log(sid,sender,msg):
    with conn() as c: c.execute("INSERT INTO chat_messages(session_id,sender,message) VALUES(?,?,?)",(sid,sender,msg))

def reply(session_id, message, phone=""):
    text=norm(message); s=get_settings(); state=load_state(session_id)
    log(session_id,"customer",message)
    answer=None; order_id=None

    # --- order flow state machine ---
    if state.get("stage")=="await_qty":
        qty=parse_qty(text)
        if qty:
            state.update(stage="await_name",qty=qty)
            answer=f"Great choice! {qty} × {state['product_name']} = Rs. {qty*state['price']}.\nMay I have your name please?"
        else:
            answer="Please tell me the quantity — e.g. *2*"
    elif state.get("stage")=="await_name":
        name=message.strip().title()
        if len(name)>=2:
            state.update(stage="await_address",customer_name=name)
            answer=f"Thanks {name}! Now please share your delivery address 🏠"
        else: answer="Please share your full name."
    elif state.get("stage")=="await_address":
        address=message.strip()
        if len(address)>=8:
            product={"id":state["product_id"],"name":state["product_name"],"price":state["price"]}
            order_id,total,fee=create_order(state["customer_name"],address,product,state["qty"],phone)
            answer=(f"✅ *Order confirmed!* Order #{order_id}\n"
                    f"{state['qty']} × {state['product_name']} — Rs. {state['qty']*state['price']}\n"
                    f"Delivery fee — Rs. {fee}\n*Total — Rs. {total}* (cash on delivery)\n"
                    f"Estimated time: {s['delivery_time']}. Shukriya {state['customer_name']}! 🙏")
            state={"stage":"idle"}
        else: answer="Please share a complete address (house, block/area, city)."

    if answer is None:
        product=find_product(text)
        order_intent=has(text,["order","chahiye","mangwa","bhej","book","lena","le lo","deliver kar","want","buy"])
        if has(text,["cancel","rehne do","stop"]) and state.get("stage")!="idle":
            state={"stage":"idle"}; answer="No problem, order cancelled. Anything else I can help with?"
        elif order_intent and product:
            qty=parse_qty(text)
            state={"stage":"await_name" if qty else "await_qty","product_id":product["id"],
                   "product_name":product["name"],"price":product["price"],"qty":qty}
            answer=(f"Great choice! {qty} × {product['name']} = Rs. {qty*product['price']}.\nMay I have your name please?"
                    if qty else f"Sure! {product['name']} is Rs. {product['price']}. How many would you like?")
        elif has(text,["menu","list","kya milta","items","dishes","khana"]) or text in ("kya hai","kya hai?"):
            answer=menu_text()
        elif product and has(text,["price","rate","kitne","kitna","cost","daam","paisa"]):
            answer=f"{product['name']} is Rs. {product['price']}. {product['description']}\nType *order {product['name'].lower()}* to place your order 😊"
        elif product and len(text.split())<=4:
            answer=f"{product['name']} — Rs. {product['price']}. {product['description']}\nWould you like to order it? Just type *order {product['name'].lower()}*"
        elif has(text,["timing","time","open","close","khul","bund","waqt","kab"]):
            answer=f"🕐 We are open {s['timings']}."
        elif has(text,["location","address","kahan","located","map","jagah"]):
            answer=f"📍 {s['location']}\nDine-in, takeaway & home delivery available."
        elif has(text,["delivery","deliver","ghar","pohanch","charges"]):
            answer=f"🛵 Home delivery available within 5 km.\nFee: Rs. {s['delivery_fee']} • Time: {s['delivery_time']}\nType *menu* to see items and order."
        elif has(text,["pay","payment","cash","easypaisa","jazzcash","paise"]):
            answer="💳 We accept Cash on Delivery, EasyPaisa & JazzCash."
        elif has(text,["halal"]):
            answer="Yes, 100% halal ingredients, prepared fresh daily ✅"
        elif has(text,["assalam","salam","hello","hi","hey","aoa"]):
            answer=s["welcome_message"]+"\n\nType *menu* to see our items 🍽️"
        elif has(text,["thank","shukriya","thanks","jazak"]):
            answer="You're most welcome! 😊 Anything else?"
        elif has(text,["order status","mera order","status"]):
            answer="Your order is being prepared fresh 🍳 It will reach you in "+s["delivery_time"]+". For urgent help call "+s["phone"]+"."
        else:
            # FAQ keyword match
            with conn() as c: faqs=rows(c.execute("SELECT * FROM faqs"))
            for f in faqs:
                kws=[k.strip() for k in (f["keywords"] or "").split(",") if k.strip()]
                if any(k in text for k in kws): answer=f["answer"]; break
            if answer is None:
                answer=gemini_reply(message) or (
                    "Sorry, I didn't fully understand 🙏 I can help with:\n"
                    "• *menu* — see all items & prices\n• *order chicken biryani* — place an order\n"
                    "• *timing* / *location* / *delivery* — shop info\n"
                    f"Or call us at {s['phone']}.")

    save_state(session_id,state); log(session_id,"bot",answer)
    return {"reply":answer,"order_id":order_id,"stage":state.get("stage","idle")}
