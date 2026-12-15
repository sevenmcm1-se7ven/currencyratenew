import csv
import datetime
import io
import os
import requests
from flask import Flask, request
from PIL import Image, ImageDraw, ImageFont

app = Flask(__name__)

BOT_TOKEN = (os.environ.get("BOT_TOKEN") or "").strip()
CSV_URL = (os.environ.get("CSV_URL") or "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else ""
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Content-Type": "application/json",
}


def clean_txt(s):
    return (s or "").replace("Binance P2P", "").replace("BINANCE P2P", "").strip(" ·-")


def avg_rate(vals):
    nums = []
    for x in vals[:3]:
        try:
            v = float(str(x).replace(",", "").strip())
            if v > 2000:
                nums.append(v)
        except Exception:
            pass
    return (sum(nums) / len(nums)) if nums else None


def get_p2p():
    try:
        r = requests.post(
            "https://api2.bybit.com/fiat/otc/item/online",
            json={"tokenId": "USDT", "currencyId": "MMK", "side": "0", "size": "10", "page": "1"},
            headers=HEADERS,
            timeout=2.5,
        )
        if r.status_code == 200:
            items = ((r.json() or {}).get("result") or {}).get("items") or []
            p = avg_rate([i.get("price") for i in items])
            if p:
                return p, "Bybit P2P"
    except Exception:
        pass

    try:
        r = requests.get(
            "https://www.okx.com/v3/c2c/tradingOrders/books?quoteCurrency=MMK&baseCurrency=USDT&side=sell",
            headers=HEADERS,
            timeout=2.5,
        )
        if r.status_code == 200:
            sell = ((r.json() or {}).get("data") or {}).get("sell") or []
            p = avg_rate([i.get("price") for i in sell])
            if p:
                return p, "OKX P2P"
    except Exception:
        pass

    try:
        r = requests.post(
            "https://www.bitget.com/v1/p2p/pub/adv/queryAdvList",
            json={"coinCode": "USDT", "fiatCode": "MMK", "side": 1, "pageNo": 1, "pageSize": 10},
            headers=HEADERS,
            timeout=2.5,
        )
        if r.status_code == 200:
            lst = ((r.json() or {}).get("data") or {}).get("dataList") or []
            p = avg_rate([i.get("price") for i in lst])
            if p:
                return p, "Bitget P2P"
    except Exception:
        pass

    return None, None


def get_usd_sell():
    sell, src = get_p2p()

    if not sell and CSV_URL:
        try:
            resp = requests.get(CSV_URL, timeout=4)
            resp.encoding = "utf-8"
            rows = [r for r in csv.reader(io.StringIO(resp.text)) if any(c.strip() for c in r)]
            if len(rows) > 1 and len(rows[1]) >= 3:
                v = float(rows[1][2].replace(",", "").strip())
                if v > 2000:
                    sell, src = v, "Sheet P2P"
        except Exception:
            pass

    if not sell:
        sell, src = 5585.0, "Fallback"

    return sell, src


def get_world_gold_oz():
    try:
        r = requests.get("https://api.gold-api.com/price/XAU", timeout=3)
        if r.status_code == 200:
            p = float((r.json() or {}).get("price") or 0)
            if p > 1000:
                return p
    except Exception:
        pass

    try:
        r = requests.get(
            "https://data-asg.goldprice.org/dbXRates/USD",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=3,
        )
        if r.status_code == 200:
            items = (r.json() or {}).get("items") or []
            if items:
                p = float(items[0].get("xauPrice") or 0)
                if p > 1000:
                    return p
    except
