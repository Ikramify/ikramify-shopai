def chat(client, sid, msg):
    r = client.post("/api/chat", json={"session_id": sid, "message": msg})
    assert r.status_code == 200
    return r.json()

def test_health(client):
    r = client.get("/health"); assert r.status_code == 200
    assert r.json()["app"] == "IkramiFy ShopAI"

def test_seed_products_and_stats(client):
    ps = client.get("/api/products").json()
    assert len(ps) >= 8 and any(p["name"] == "Chicken Biryani" for p in ps)
    s = client.get("/api/stats").json()
    assert s["today_orders"] >= 1 and len(s["chart"]) == 7

def test_bot_menu_roman_urdu(client):
    out = chat(client, "t-menu", "menu dikhao")
    assert "Chicken Biryani" in out["reply"] and "Rs." in out["reply"]

def test_bot_price_roman_urdu(client):
    out = chat(client, "t-price", "chicken biryani kitne ki hai?")
    assert "350" in out["reply"]

def test_bot_timing_location_delivery(client):
    assert "11:00" in chat(client, "t1", "timing kya hai?")["reply"]
    assert "Karachi" in chat(client, "t2", "location kahan hai?")["reply"]
    assert "150" in chat(client, "t3", "delivery charges?")["reply"]

def test_bot_greeting_and_fallback(client):
    assert "Welcome" in chat(client, "t4", "Assalam-o-Alaikum")["reply"]
    assert "menu" in chat(client, "t5", "xyzqq random words")["reply"].lower()

def test_full_order_flow_creates_real_order(client):
    sid = "t-order"
    out = chat(client, sid, "order 2 chicken biryani")
    assert "name" in out["reply"].lower()
    out = chat(client, sid, "Ali Raza")
    assert "address" in out["reply"].lower()
    out = chat(client, sid, "House 12, Block A, Karachi")
    assert out["order_id"] and "confirmed" in out["reply"].lower()
    assert "850" in out["reply"]  # 2*350 + 150 delivery
    order = client.get(f"/api/orders/{out['order_id']}").json()
    assert order["customer_name"] == "Ali Raza" and order["status"] == "New"
    assert order["items"][0]["qty"] == 2

def test_order_flow_asks_quantity(client):
    out = chat(client, "t-qty", "mujhe zinger burger chahiye")
    assert "how many" in out["reply"].lower()
    out = chat(client, "t-qty", "3")
    assert "name" in out["reply"].lower()

def test_products_crud(client):
    p = client.post("/api/products", json={"name": "Test Lassi", "price": 250,
                    "category": "Drinks", "description": "Sweet lassi"}).json()
    assert p["id"]
    p2 = client.put(f"/api/products/{p['id']}", json={**p, "price": 300}).json()
    assert p2["price"] == 300
    assert client.delete(f"/api/products/{p['id']}").status_code == 200
    assert client.delete(f"/api/products/{p['id']}").status_code == 404

def test_order_status_filter_and_update(client):
    orders = client.get("/api/orders?status=New").json()
    assert all(o["status"] == "New" for o in orders)
    oid = orders[0]["id"]
    out = client.patch(f"/api/orders/{oid}/status", json={"status": "Preparing"}).json()
    assert out["status"] == "Preparing"
    assert client.patch(f"/api/orders/{oid}/status", json={"status": "Bogus"}).status_code == 422

def test_settings_and_faqs(client):
    s = client.put("/api/settings", json={"values": {"delivery_fee": "200"}}).json()
    assert s["delivery_fee"] == "200"
    client.put("/api/settings", json={"values": {"delivery_fee": "150"}})
    f = client.post("/api/faqs", json={"question": "Parking?", "answer": "Yes, free parking.",
                                       "keywords": "parking,car"}).json()
    assert "parking" in chat(client, "t-faq", "parking hai?")["reply"].lower()
    assert client.delete(f"/api/faqs/{f['id']}").status_code == 200

def test_daily_report(client):
    r = client.get("/api/report/today").json()
    assert r["orders"] >= 1 and r["revenue"] > 0 and "Daily Report" in r["text"]
