from fastapi import Form
import smtplib
from email.mime.text import MIMEText
# -------------------------------
# FastAPI app
# -------------------------------
alerts = []  # In-memory list for alerts: [{'asin': str, 'estimated_price': float, 'email': str}]
def send_email(to_email, subject, body):
    # Simple SMTP example, configure as needed
    smtp_server = os.getenv('SMTP_SERVER', 'localhost')
    smtp_port = int(os.getenv('SMTP_PORT', 25))
    smtp_user = os.getenv('SMTP_USER', 'rameswarreddy78@gmail.com')
    smtp_pass = os.getenv('SMTP_PASS', 'szcahfcturscoeqr')
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = smtp_user or 'noreply@example.com'
    msg['To'] = to_email
    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            if smtp_user and smtp_pass:
                server.login(smtp_user, smtp_pass)
            server.sendmail(msg['From'], [to_email], msg.as_string())
    except Exception as e:
        print(f"Email send failed: {e}")
# -------------------------------
# Routes
# -------------------------------

    # Price alert endpoint
    @app.post("/set-alert")
    def set_alert(
        asin: str = Form(...),
        estimated_price: float = Form(...),
        email: str = Form(...)
    ):
        alerts.append({"asin": asin, "estimated_price": estimated_price, "email": email})
        return {"alert_set": True, "asin": asin, "estimated_price": estimated_price, "email": email}
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, HttpUrl
import subprocess
import shlex
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Price  # Make sure Base is imported here from models.py
from apscheduler.schedulers.background import BackgroundScheduler
from typing import Optional

# -------------------------------
# Config
# -------------------------------
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///../data/prices.db')
SCRAPY_PROJECT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scrapy_project'))

TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), 'templates')
templates = Jinja2Templates(directory=TEMPLATES_PATH)

# -------------------------------
# Database setup
# -------------------------------
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

# -------------------------------
# FastAPI app
# -------------------------------
app = FastAPI(title="Amazon Price Tracker")

# Background scheduler
scheduler = BackgroundScheduler()
scheduler.start()

# -------------------------------
# Request Models
# -------------------------------
class CrawlRequest(BaseModel):
    url: Optional[HttpUrl] = None
    asin: Optional[str] = None

# -------------------------------
# Routes
# -------------------------------

@app.get("/", response_class=HTMLResponse)
def view_products(request: Request, limit: int = 100):
    session = SessionLocal()
    try:
        q = session.query(Price).order_by(Price.timestamp.desc()).limit(limit).all()
    finally:
        session.close()

    return templates.TemplateResponse("products.html", {
        "request": request,
        "products": q
    })


@app.post("/start-crawl")
async def start_crawl(req: CrawlRequest, background_tasks: BackgroundTasks):
    if not (req.url or req.asin):
        raise HTTPException(status_code=400, detail="Provide url or asin")

    if req.url:
        cmd = f"scrapy crawl amazon_spider -a url='{req.url}'"
    else:
        cmd = f"scrapy crawl amazon_spider -a asin={req.asin}"

    def run():
        subprocess.run(shlex.split(cmd), cwd=SCRAPY_PROJECT_PATH)

    background_tasks.add_task(run)
    return {"status": "started", "cmd": cmd}


@app.get("/products")
def list_products(limit: int = 100):
    session = SessionLocal()
    try:
        q = session.query(Price).order_by(Price.timestamp.desc()).limit(limit).all()
        # Check alerts for each product
        for alert in alerts:
            for p in q:
                if p.asin == alert['asin'] and p.price is not None and p.price < alert['estimated_price']:
                    send_email(
                        alert['email'],
                        f"Price Alert for {p.title}",
                        f"The price for {p.title} (ASIN: {p.asin}) is now {p.price} {p.currency}, below your alert price of {alert['estimated_price']}!"
                    )
                    # Remove alert after sending
                    alerts.remove(alert)
        return [
            dict(
                id=p.id,
                asin=p.asin,
                title=p.title,
                price=p.price,
                currency=p.currency,
                timestamp=p.timestamp,
                url=p.url
            ) for p in q
        ]
    finally:
        session.close()


@app.get("/products/{asin}")
def product_history(asin: str, limit: int = 200):
    session = SessionLocal()
    try:
        q = session.query(Price).filter(Price.asin == asin).order_by(Price.timestamp.desc()).limit(limit).all()
        if not q:
            raise HTTPException(status_code=404, detail="No data")
        return [
            dict(
                price=p.price,
                currency=p.currency,
                timestamp=p.timestamp
            ) for p in q
        ]
    finally:
        session.close()


@app.post("/schedule")
def schedule_crawl(asin: str, interval_minutes: Optional[int] = None):
    job_id = f"crawl_{asin}"
    if interval_minutes:
        scheduler.add_job(
            lambda: subprocess.run(shlex.split(f"scrapy crawl amazon_spider -a asin={asin}"), cwd=SCRAPY_PROJECT_PATH),
            'interval',
            minutes=interval_minutes,
            id=job_id,
            replace_existing=True
        )
        return {"scheduled": True, "asin": asin, "interval_minutes": interval_minutes}
    else:
        raise HTTPException(status_code=400, detail="provide interval_minutes")
