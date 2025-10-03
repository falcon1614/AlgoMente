from Dhan.connection import static_connection,websocket_connection
import json
import _thread
import time
import rel
import websocket

# Initialize clients
dhan = static_connection()
WS_URL = websocket_connection()

# Example subscription message (Ticker Packet = RequestCode 15)
subscribe_message = {
    "RequestCode": 15,
    "InstrumentCount": 2,
    "InstrumentList": [{"ExchangeSegment": "NSE_EQ", "SecurityId": "1333"},{"ExchangeSegment": "BSE_EQ", "SecurityId": "532540"}]
}

def on_message(ws, message):
    print("Raw Binary Data Received:", message)

def on_error(ws, error):
    print("Error:", error)

def on_close(ws, close_status_code, close_msg):
    print("WebSocket closed:", close_msg)

def on_open(ws):
    print("WebSocket connection established ✅")
    ws.send(json.dumps(subscribe_message))
    print("Subscribed to instruments")


if __name__ == "__main__":
    websocket.enableTrace('True')
    ws = websocket.WebSocketApp(
        WS_URL,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    ws.run_forever(dispatcher=rel, reconnect=5)
    rel.signal(2, rel.abort)
    rel.dispatch()
