from dhanhq import DhanContext, MarketFeed
from Dhan.WebSocket.dhan_connection import static_connection, websocket_connection

# Initialize context
dhan_context = static_connection()

# Structure for subscribing: (exchange_segment, security_id, subscription_type)
instruments = [
    (MarketFeed.NSE, "1333", MarketFeed.Ticker),
    (MarketFeed.NSE, "1333", MarketFeed.Quote),
    (MarketFeed.NSE, "1333", MarketFeed.Full),
    (MarketFeed.NSE, "11915", MarketFeed.Ticker),
    (MarketFeed.NSE, "11915", MarketFeed.Full)
]

version = "v2"  # Latest version

# Initialize MarketFeed
data_feed = MarketFeed(dhan_context, instruments, version)

# Start streaming data
try:
    print("Starting MarketFeed...")
    data_feed.run_forever()
except KeyboardInterrupt:
    print("Stopped by user.")
except Exception as e:
    print("Error:", e)
