import os, sqlite3, json
from datetime import datetime, timedelta, date
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("SHOPAI_DB", BASE / "shopai.db"))

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def rows(cur): return [dict(r) for r in cur.fetchall()]

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, price INTEGER NOT NULL, category TEXT DEFAULT 'General', description TEXT DEFAULT '', available INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS faqs(id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT NOT NULL, answer TEXT NOT NULL, keywords TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT NOT NULL, phone TEXT DEFAULT '', address TEXT DEFAULT '', items TEXT NOT NULL, total INTEGER NOT NULL, delivery_fee INTEGER DEFAULT 0, status TEXT DEFAULT 'New', source TEXT DEFAULT 'WhatsApp', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chat_sessions(session_id TEXT PRIMARY KEY, state TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS chat_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, sender TEXT, message TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""

DEFAULT_SETTINGS = {
 "shop_name":"IkramiFy Demo Kitchen","tagline":"Fresh, hot & delivered fast",
 "timings":"11:00 AM – 11:00 PM (Mon–Sun)","location":"Main Bazaar Road, Near NIPA Chowrangi, Karachi",
 "delivery_fee":"150","delivery_time":"35–45 minutes","phone":"+92 301 0226151",
 "welcome_message":"Assalam-o-Alaikum! Welcome to IkramiFy Demo Kitchen 🍽️ Ask me for the menu, prices, or place your order right here."
}
PRODUCTS = [
 ("Chicken Biryani",350,"Rice","Spicy Sindhi chicken biryani with raita & salad"),
 ("Beef Biryani",450,"Rice","Tender beef layered biryani, Friday special"),
 ("Chicken Karahi (Half)",1200,"Main Course","Desi ghee chicken karahi, serves 2–3"),
 ("Chicken Tikka (Leg)",320,"BBQ","Charcoal-grilled tikka with mint chutney"),
 ("Seekh Kebab (4 pcs)",480,"BBQ","Juicy beef seekh kebabs"),
 ("Zinger Burger",420,"Fast Food","Crispy zinger with fries & drink"),
 ("Loaded Fries",380,"Fast Food","Cheese, chicken chunks & house sauce"),
 ("Daal Fry",280,"Main Course","Ghee tarka daal, homestyle"),
 ("Mint Margarita",200,"Drinks","Fresh mint & lemon cooler"),
 ("Kheer",180,"Dessert","Traditional rice pudding with pistachio"),
]
FAQS = [
 ("Do you offer home delivery?","Yes! We deliver within 5 km. Delivery fee is Rs. 150 and it takes 35–45 minutes.","delivery,deliver,home,ghar,pohanch"),
 ("What are your timings?","We are open 11:00 AM – 11:00 PM, seven days a week.","timing,time,open,close,khul,bund,waqt"),
 ("Where are you located?","Main Bazaar Road, Near NIPA Chowrangi, Karachi. Dine-in and takeaway both available.","location,address,kahan,located,map"),
 ("How can I pay?","Cash on delivery, EasyPaisa, and JazzCash are accepted.","pay,payment,cash,easypaisa,jazzcash,paise"),
 ("Is the food halal?","Yes, 100% halal ingredients, prepared fresh daily.","halal"),
]

def init_db(seed=True):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with conn() as c:
        c.executescript(SCHEMA)
        for k,v in DEFAULT_SETTINGS.items():
            c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",(k,v))
        if seed and c.execute("SELECT COUNT(*) n FROM products").fetchone()["n"]==0:
            c.executemany("INSERT INTO products(name,price,category,description) VALUES(?,?,?,?)",PRODUCTS)
            c.executemany("INSERT INTO faqs(question,answer,keywords) VALUES(?,?,?)",FAQS)
            seed_orders(c)

def seed_orders(c):
    prods = rows(c.execute("SELECT * FROM products"))
    by={p["name"]:p for p in prods}
    names=["Ali Raza","Fatima Khan","Usman Tariq","Ayesha Malik","Bilal Ahmed","Hira Shahid","Hamza Sheikh","Zainab Noor","Omar Farooq","Mahnoor Aslam","Ahmed Raza","Sana Iqbal"]
    plan=[("Chicken Biryani",2),("Zinger Burger",1),("Chicken Karahi (Half)",1),("Seekh Kebab (4 pcs)",2),("Loaded Fries",1),("Beef Biryani",2),("Chicken Tikka (Leg)",3),("Daal Fry",2),("Mint Margarita",4),("Kheer",2)]
    statuses=["Delivered","Delivered","Delivered","Preparing","New"]
    idx=0
    for d in range(6,-1,-1):
        count = 3 if d>0 else 5
        for j in range(count):
            name,qty = plan[idx % len(plan)]; p=by[name]
            items=[{"product_id":p["id"],"name":name,"price":p["price"],"qty":qty}]
            total=p["price"]*qty+150
            dt=datetime.now()-timedelta(days=d, hours=(j*2)%8)
            status = statuses[j % len(statuses)] if d==0 else "Delivered"
            c.execute("INSERT INTO orders(customer_name,phone,address,items,total,delivery_fee,status,source,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
              (names[idx%len(names)],f"+92 3{10+idx} 5550{100+idx}",f"House {12+idx}, Block {chr(65+idx%6)}, Karachi",json.dumps(items),total,150,status,"WhatsApp",dt.strftime("%Y-%m-%d %H:%M:%S")))
            idx+=1

def get_settings():
    with conn() as c:
        return {r["key"]:r["value"] for r in c.execute("SELECT * FROM settings")}
