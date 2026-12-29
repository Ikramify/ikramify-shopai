<p align="center"><img src="logo.png" width="140" alt="IkramiFy ShopAI logo"></p>

# IkramiFy ShopAI 🍽️

**WhatsApp Business Auto-Reply + Order Manager for small shops & restaurants in Pakistan.**

### ▶️ Live Preview: https://ikramify.github.io/ikramify-shopai/

Open the link and use the whole tool right in your browser — dashboard, orders, menu,
WhatsApp simulator with auto-replies, settings, FAQs, and daily report. No sign-up, no install.

> **Try it like a customer:** go to **WhatsApp Simulator**, type `menu dikhao`,
> then `order 2 chicken biryani`, give your name and address — and watch the order
> appear live in **Orders** and **Dashboard**.

---

## ✨ Features

- **📊 Dashboard** — animated stat counters (today's orders, revenue, pending, customers),
  animated 7-day sales chart, recent orders
- **🧾 Orders** — filter by status, move orders New → Preparing → Delivered / Cancelled,
  full order detail view
- **🍽️ Menu / Products** — add, edit, delete items; available/hidden toggle the bot respects instantly
- **💬 WhatsApp Simulator** — phone-style chat with typing indicator and quick-reply chips.
  The auto-reply bot understands **English + Roman Urdu**: menu, prices (`biryani kitne ki hai?`),
  timings, location, delivery charges, payment (Cash / EasyPaisa / JazzCash), halal, greetings —
  and captures orders step by step (item → quantity → name → address), creating real orders
- **⚙️ Settings + FAQs** — shop name, timings, location, delivery fee/time, welcome message,
  and a FAQ knowledge base the bot answers from instantly
- **📈 Daily Report** — orders, revenue, delivered/pending, top items, copy-for-WhatsApp, export `.txt`
- **🎨 Calm, soft, professional IkramiFy theme** — soft navy, mint-teal gradient, rounded cards,
  smooth animations & transitions everywhere, mobile responsive, reduced-motion support

## 🧠 How it works

This repo contains **two editions** of ShopAI:

| Edition | Where | How it runs |
|---|---|---|
| **Live Preview (GitHub Pages)** | `index.html` (repo root) | 100% in-browser: the bot engine and data store are ported to JavaScript, data persists in `localStorage`. Zero backend — that's why the whole tool works on GitHub Pages. Use **Settings → Reset demo data** to restore the demo. |
| **Full-Stack Edition** | `app/`, `static/`, `tests/` | Python **FastAPI + SQLite** backend with REST APIs, the same frontend, optional Gemini AI enhancement via `GEMINI_API_KEY`, and a pytest suite. This is the production path for connecting a real shop. |

The bot logic (intent matching, Roman Urdu understanding, order-capture state machine)
is identical in both editions — the Pages version is a faithful JavaScript port of `app/bot.py`.

## 🛠️ Tech Stack

- **Live preview:** HTML + CSS + vanilla JavaScript (single self-contained `index.html`, Inter font)
- **Full-stack:** Python, FastAPI, Pydantic, SQLite, vanilla JS frontend
- **Optional AI:** Google Gemini API (free tier) for smarter replies in the full-stack edition
- **Tests:** pytest (backend) · Node test harness (in-browser bot/store logic)

## 🚀 Run Locally

**Live-preview edition** — just open `index.html` in a browser, or:

```bash
python -m http.server 8000
# open http://localhost:8000
```

**Full-stack edition:**

```bash
pip install -r requirements.txt
python run.py
# open http://localhost:8000
```

No API key needed. Optionally copy `.env.example` to `.env` and add `GEMINI_API_KEY`
for AI-enhanced replies. Run backend tests with `pytest`.

## 🗺️ Roadmap

- [ ] Real **WhatsApp Business API** integration (Meta Cloud API webhooks → same bot engine)
- [ ] Multi-item cart orders in chat
- [ ] Shop owner login + multi-shop support
- [ ] Order notifications & delivery rider assignment
- [ ] Payments: EasyPaisa / JazzCash payment links
- [ ] Urdu script (اردو) language support
- [ ] Analytics: peak hours, repeat customers, item trends

## 👨‍💻 Developer

Built by **Ikramullah Soomro** — DevOps Engineer @ **IkramiFy**

- GitHub: https://github.com/Ikramify
- LinkedIn: https://www.linkedin.com/in/ikramullah-soomro/
- Portfolio: https://linktr.ee/ikramportfolio
- Email: ikramifystudio@gmail.com

---

*IkramiFy ShopAI — part of the IkramiFy product family, built in public.*

## Contact

**Ikramullah Soomro** — DevOps Engineer @ IkramiFy

- **Email:** [ikramifystudio@gmail.com](mailto:ikramifystudio@gmail.com)
- **WhatsApp:** [+92 301 0226151](https://wa.me/923010226151)
- **LinkedIn:** https://www.linkedin.com/in/ikramullah-soomro/
- **GitHub:** https://github.com/Ikramify
- **Portfolio:** https://linktr.ee/ikramportfolio

For a project, collaboration or client order, contact Ikramullah Soomro directly by email or WhatsApp.
