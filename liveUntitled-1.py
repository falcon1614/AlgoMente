import websocket
import json
import threading

latest_price = {}
allowed_Symbols = ['btcusdt', 'ethusdt','bnbusdt','solusdt','xrpusdt','dogeusdt','adausdt']

def on_message(ws, message):
    try:
        data = json.loads(message)
        # Binance ticker stream has keys like {'e': '24hrTicker', 's': 'BTCUSDT', 'c': '26000.00', ...}
        if "s" in data and "c" in data:
            symbol = data['s'].lower()
            price = float(data['c'])
            latest_price[symbol.upper()] = price
            print(f"{symbol.upper()}: {price}")
        else:
            print("Other message:", data)
    except Exception as e:
        print(f"Error Processing message: {e}, message: {message}")

def on_error(ws, error):
    print("Error:", error)

def on_close(ws, close_status_code, close_msg):
    print("## Closed ##", close_status_code, close_msg)

def on_open(ws):
    print("## Opened ##")
    params = [f"{symbol}@ticker" for symbol in allowed_Symbols]
    subscribe_message = {
        "method": "SUBSCRIBE",
        "params": params,
        "id": 1
    }
    print("Sending subscription:", subscribe_message)  # Debug print
    ws.send(json.dumps(subscribe_message))

def start_websocket():
    websocket.enableTrace(True)  # enable debug logging
    ws = websocket.WebSocketApp(
        "wss://stream.binance.com:9443/ws",
        on_message=on_message,
        on_error=on_error,
        on_close=on_close,
        on_open=on_open
    )
    ws.run_forever()

# Run in background thread
ws_thread = threading.Thread(target=start_websocket)
ws_thread.daemon = True
ws_thread.start()
