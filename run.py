"""Start IkramiFy ShopAI with one command:  python run.py"""
import os
import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print("\n  IkramiFy ShopAI is starting...")
    print(f"  Open in your browser:  http://localhost:{port}\n")
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)
