import dotenv
import os
from dhanhq import DhanContext, dhanhq

# Static connection
def static_connection():
    dotenv.load_dotenv()
    CLIENT_ID = os.getenv("CLIENT_ID")
    ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
    return DhanContext(CLIENT_ID, ACCESS_TOKEN)

# WebSocket URL
def websocket_connection():
    # Load environment variables once
    dotenv.load_dotenv()
    CLIENT_ID = os.getenv("CLIENT_ID")
    ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
    return f"wss://api-feed.dhan.co?version=2&token={ACCESS_TOKEN}&clientId={CLIENT_ID}&authType=2"
