from flask import Flask
from threading import Thread
import requests
import pandas as pd
import ta
import time

# ================== SETTINGS ==================
API_KEY = "1bc7aca30780448284e22273c145100c"
TOKEN = "8440165051:AAHgmDVYvSlp2d0bp5goIm9kE7hAgeJy3uA"
CHAT_ID = "8440165051"

PRICE_MULTIPLIER = 1

# ==============================================

app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": message})

def get_gold_data():
    url = f"https://api.twelvedata.com/time_series?symbol=XAU/USD&interval=15min&outputsize=200&apikey={API_KEY}"
    data = requests.get(url).json()
    df = pd.DataFrame(data["values"])
    df["close"] = df["close"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)
    df = df[::-1]
    return df

def check_signal():
    df = get_gold_data()

    df['ema50'] = ta.trend.ema_indicator(df['close'], window=50)
    df['ema200'] = ta.trend.ema_indicator(df['close'], window=200)
    df['rsi'] = ta.momentum.rsi(df['close'], window=14)
    df['atr'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=14)

    last = df.iloc[-1]

    signal = None

    if last['ema50'] > last['ema200'] and last['rsi'] < 35:
        signal = "BUY"
    elif last['ema50'] < last['ema200'] and last['rsi'] > 65:
        signal = "SELL"

    real_price = last['close'] * PRICE_MULTIPLIER
    real_atr = last['atr'] * PRICE_MULTIPLIER

    return signal, real_price, real_atr

# ================= START =================

keep_alive()
print("Gold Bot Running 24/7...")

last_signal = None

while True:
    try:
        signal, price, atr = check_signal()

        if signal and signal != last_signal:

            sl_distance = atr * 1.5
            tp_distance = atr * 3

            if signal == "BUY":
                entry = price + 1
                sl = entry - sl_distance
                tp = entry + tp_distance
                entry_text = f"Buy Above {round(entry,2)}"
            else:
                entry = price - 1
                sl = entry + sl_distance
                tp = entry - tp_distance
                entry_text = f"Sell Below {round(entry,2)}"

            message = f"""
XAUUSD SIGNAL

{entry_text}

StopLoss: {round(sl,2)}
TakeProfit: {round(tp,2)}

RR: 1:2
"""
            send_telegram(message)
            last_signal = signal

        time.sleep(900)

    except Exception as e:
        print("Error:", e)
        time.sleep(60)
