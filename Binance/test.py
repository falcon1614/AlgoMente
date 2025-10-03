from binance.client import Client
import os
import dotenv
import time

dotenv.load_dotenv()

# Get environment variables (must be strings, not bare names)
api_key = os.getenv("API_KEY")
secret_key = os.getenv("SECRET_KEY")

# Initialize Binance client
client = Client(api_key, secret_key,testnet=True)
client.get_account()
