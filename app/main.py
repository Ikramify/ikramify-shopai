import json
from datetime import date, timedelta
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import conn, rows, init_db, get_settings
from . import bot

BASE=Path(__file__).resolve().parent.parent
app=FastAPI(title="IkramiFy ShopAI",version="1.0.0",
            description="WhatsApp Business Auto-Reply + Order Manager by IkramiFy")
init_db()

class ProductIn(BaseModel):
    name:str=Field(min_length=1,max_length=120); price:int=Field(gt=0)
    category:str="General"; description:str=""; available:bool=True
class OrderStatus(BaseModel): status:str
class ChatIn(BaseModel):
    session_id:str=Field(min_length=1); message:str=Field(min_length=1,max_length=1000); phone:str=""
class SettingsIn(BaseModel): values:dict
class FaqIn(BaseModel): question:str=Field(min_length=1); answer:str=Field(min_length=1); keywords:str=""

def order_out(r):
    r=dict(r); r["items"]=json.loads(r["items"]); return r

@app.get("/health")
def health(): return {"status":"ok","app":"IkramiFy ShopAI","version":"1.0.0"}

# ---------- stats / report ----------
@app.get("/api/stats")
def stats():
    today=date.today().isoformat()
    with conn() as c:
        t=c.execute("SELECT COUNT(*) n,COALESCE(SUM(total),0) rev FROM orders WHERE date(created_at)=? AND status!='Cancelled'",(today,)).fetchone()
        pending=c.execute("SELECT COUNT(*) n FROM orders WHERE status IN ('New','Preparing')").fetchone()["n"]
        customers=c.execute("SELECT COUNT(DISTINCT customer_name) n FROM orders").fetchone()["n"]
        chart=[]
        for d in range(6,-1,-1):
            day=(date.today()-timedelta(days=d)).isoformat()
            r=c.execute("SELECT COUNT(*) n,COALESCE(SUM(total),0) rev FROM orders WHERE date(created_at)=? AND status!='Cancelled'",(day,)).fetchone()
            chart.append({"date":day,"label":(date.today()-timedelta(days=d)).strftime("%a"),"orders":r["n"],"revenue":r["rev"]})
        recent=[order_out(r) for r in c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 6")]
    return {"today_orders":t["n"],"today_revenue":t["rev"],"pending":pending,
            "customers":customers,"chart":chart,"recent_orders":recent}

@app.get("/api/report/today")
def report():
    today=date.today().isoformat()
    with conn() as c:
        orders=[order_out(r) for r in c.execute("SELECT * FROM orders WHERE date(created_at)=? ORDER BY id",(today,))]
    valid=[o for o in orders if o["status"]!="Cancelled"]
    items={}
    for o in valid:
        for i in o["items"]: items[i["name"]]=items.get(i["name"],0)+i["qty"]
    top=sorted(items.items(),key=lambda x:-x[1])[:5]
    s=get_settings()
    text=(f"📊 {s['shop_name']} — Daily Report ({today})\n"
          f"Orders: {len(valid)}  •  Revenue: Rs. {sum(o['total'] for o in valid)}\n"
          f"Delivered: {sum(1 for o in orders if o['status']=='Delivered')}  •  Pending: {sum(1 for o in orders if o['status'] in ('New','Preparing'))}\n"
          "Top items: "+", ".join(f"{n} ×{q}" for n,q in top)+"\n— IkramiFy ShopAI")
    return {"date":today,"orders":len(valid),"revenue":sum(o["total"] for o in valid),
            "delivered":sum(1 for o in orders if o["status"]=="Delivered"),
            "pending":sum(1 for o in orders if o["status"] in ("New","Preparing")),
            "cancelled":sum(1 for o in orders if o["status"]=="Cancelled"),
            "top_items":[{"name":n,"qty":q} for n,q in top],"text":text}

# ---------- products ----------
@app.get("/api/products")
def list_products():
    with conn() as c: return rows(c.execute("SELECT * FROM products ORDER BY category,name"))
@app.post("/api/products",status_code=201)
def add_product(p:ProductIn):
    with conn() as c:
        cur=c.execute("INSERT INTO products(name,price,category,description,available) VALUES(?,?,?,?,?)",
                      (p.name,p.price,p.category,p.description,int(p.available)))
        return dict(c.execute("SELECT * FROM products WHERE id=?",(cur.lastrowid,)).fetchone())
@app.put("/api/products/{pid}")
def update_product(pid:int,p:ProductIn):
    with conn() as c:
        if not c.execute("SELECT id FROM products WHERE id=?",(pid,)).fetchone(): raise HTTPException(404,"Product not found")
        c.execute("UPDATE products SET name=?,price=?,category=?,description=?,available=? WHERE id=?",
                  (p.name,p.price,p.category,p.description,int(p.available),pid))
        return dict(c.execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone())
@app.delete("/api/products/{pid}")
def delete_product(pid:int):
    with conn() as c:
        cur=c.execute("DELETE FROM products WHERE id=?",(pid,))
        if cur.rowcount==0: raise HTTPException(404,"Product not found")
    return {"deleted":pid}

# ---------- orders ----------
@app.get("/api/orders")
def list_orders(status:str|None=Query(None)):
    with conn() as c:
        q="SELECT * FROM orders"; args=[]
        if status and status!="All": q+=" WHERE status=?"; args=[status]
        return [order_out(r) for r in c.execute(q+" ORDER BY id DESC",args)]
@app.get("/api/orders/{oid}")
def get_order(oid:int):
    with conn() as c:
        r=c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
    if not r: raise HTTPException(404,"Order not found")
    return order_out(r)
@app.patch("/api/orders/{oid}/status")
def set_status(oid:int,body:OrderStatus):
    if body.status not in ("New","Preparing","Delivered","Cancelled"):
        raise HTTPException(422,"Invalid status")
    with conn() as c:
        cur=c.execute("UPDATE orders SET status=? WHERE id=?",(body.status,oid))
        if cur.rowcount==0: raise HTTPException(404,"Order not found")
        return order_out(c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone())

# ---------- settings & faqs ----------
@app.get("/api/settings")
def settings(): return get_settings()
@app.put("/api/settings")
def update_settings(body:SettingsIn):
    with conn() as c:
        for k,v in body.values.items():
            c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,str(v)))
    return get_settings()
@app.get("/api/faqs")
def list_faqs():
    with conn() as c: return rows(c.execute("SELECT * FROM faqs ORDER BY id"))
@app.post("/api/faqs",status_code=201)
def add_faq(f:FaqIn):
    with conn() as c:
        cur=c.execute("INSERT INTO faqs(question,answer,keywords) VALUES(?,?,?)",(f.question,f.answer,f.keywords))
        return dict(c.execute("SELECT * FROM faqs WHERE id=?",(cur.lastrowid,)).fetchone())
@app.put("/api/faqs/{fid}")
def update_faq(fid:int,f:FaqIn):
    with conn() as c:
        cur=c.execute("UPDATE faqs SET question=?,answer=?,keywords=? WHERE id=?",(f.question,f.answer,f.keywords,fid))
        if cur.rowcount==0: raise HTTPException(404,"FAQ not found")
        return dict(c.execute("SELECT * FROM faqs WHERE id=?",(fid,)).fetchone())
@app.delete("/api/faqs/{fid}")
def delete_faq(fid:int):
    with conn() as c:
        cur=c.execute("DELETE FROM faqs WHERE id=?",(fid,))
        if cur.rowcount==0: raise HTTPException(404,"FAQ not found")
    return {"deleted":fid}

# ---------- chat ----------
@app.post("/api/chat")
def chat(body:ChatIn): return bot.reply(body.session_id,body.message,body.phone)

# ---------- frontend ----------
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
@app.get("/")
def index(): return FileResponse(BASE/"static"/"index.html")
