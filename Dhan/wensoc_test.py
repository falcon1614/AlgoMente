# %% [markdown]
# # 🟢 Step 1: Imports

# %%
from Dhan.connection import static_connection, websocket_connection
import websocket
import json
import threading
import rel
import time
import pandas as pd

# %% [markdown]
# ## 🟢 Step 2: Initialize clients

# %%
dhan = static_connection()
WS_URL = websocket_connection()

# %%
import jwt, time
import jwt
token = WS_URL.split("token=")[1].split("&")[0]
print(token)
payload = jwt.decode(token, options={"verify_signature": False})
print("Token expires at:", time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(payload["exp"])))

# %%
import base64, json, time

# Extract JWT token from your WS_URL
token = WS_URL.split("token=")[1].split("&")[0]

# JWT is in 3 parts: header.payload.signature
parts = token.split(".")
payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)  # fix padding
payload = json.loads(base64.urlsafe_b64decode(payload_b64))

# Show payload
print("Decoded Payload:", json.dumps(payload, indent=2))

# Expiry check
exp_time = payload.get("exp")
if exp_time:
    print("Token expires at:", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(exp_time)))
else:
    print("No expiry found in token")


# %% [markdown]
# ## 🟢 Step 3: Subscription Message

# %%
subscribe_message = {
  "RequestCode": 15,
  "InstrumentCount": 1,
  "InstrumentList": [
    {"ExchangeSegment": "NSE_EQ", "SecurityId": "2285"}
  ]
}

# %% [markdown]
# # 🟢 Step 4: WebSocket Event Handlers

# %%
import struct
import pandas as pd
from datetime import datetime

# Empty DataFrame for ticks
tick_df = pd.DataFrame(columns=[
    "time", "security_id", "ltp", "qty", "bid", "ask", "open", "high", "low", "close"
])

def decode_dhan_tick(message: bytes):
    """
    Decode binary tick message from Dhan (RequestCode 15).
    """
    fmt = "<iiiiiqiqiiiiiiq"  # little-endian format
    unpacked = struct.unpack(fmt, message[:72])  # first 72 bytes

    tick = {
        "exchange": unpacked[0],
        "security_id": unpacked[1],
        "ltp": unpacked[2] / 100,   # convert paisa -> Rs
        "qty": unpacked[3],
        "total_qty": unpacked[4],
        "avg_price": unpacked[5] / 100,
        "bid": unpacked[6] / 100,
        "bid_qty": unpacked[7],
        "ask": unpacked[8] / 100,
        "ask_qty": unpacked[9],
        "open": unpacked[10] / 100,
        "high": unpacked[11] / 100,
        "low": unpacked[12] / 100,
        "close": unpacked[13] / 100,
        "last_trade_time": datetime.fromtimestamp(unpacked[14] / 1000)
    }
    return tick

def on_message(ws, message):
    global tick_df
    try:
        tick = decode_dhan_tick(message)
        tick["time"] = pd.Timestamp.now()

        tick_df = pd.concat([tick_df, pd.DataFrame([tick])], ignore_index=True)
        print(tick_df.tail(5))  # print last 5 ticks

    except Exception as e:
        print("Decode error:", e, "Raw:", message[:50])


def on_error(ws, error):
    print("Error:", error)

def on_close(ws, close_status_code, close_msg):
    print("WebSocket closed:", close_msg)
    if close_status_code == 429:  # too many requests
        wait = 300  # 5 minutes
    else:
        wait = 30  # 30 seconds
    print(f"Reconnecting in {wait} seconds...")
    time.sleep(wait)
    ws.run_forever(ping_interval=30, ping_timeout=10)

subscribed = False

def on_open(ws):
    subscribe_message = {
        "RequestCode": 15,
        "InstrumentCount": 1,
        "InstrumentList": [
            {"ExchangeSegment": "NSE_EQ", "SecurityId": "1333"}  # Reliance for testing
        ]
    }
    ws.send(json.dumps(subscribe_message))
    print("✅ Subscription sent")

# %% [markdown]
# # 🟢 Step 5: Running the WebSocket

# %%
if __name__ == "__main__":
    websocket.enableTrace(True)
    ws = websocket.WebSocketApp(
        WS_URL,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    ws.run_forever(ping_interval=30, ping_timeout=10)
    rel.signal(2, rel.abort)
    rel.dispatch()
