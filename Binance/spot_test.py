from binance.client import Client
from binance import ThreadedWebsocketManager, ThreadedDepthCacheManager
import os
import dotenv
import time

# Load environment variables
dotenv.load_dotenv()

api_key = os.getenv("API_KEY")
secret_key = os.getenv("SECRET_KEY")

# Initialize client (set testnet=False for live trading)
client = Client(api_key, secret_key, testnet=True)
print("Server time:", client.get_server_time())
print(api_key, secret_key)

# Trading parameters
symbol = 'BTCUSDT'
buy_price_threshold = 6000
sell_price_threshold = 6800
quantity = 0.0001

def get_current_price(symbol):
    """Fetch current market price."""
    ticker = client.get_symbol_ticker(symbol=symbol)
    return float(ticker["price"])

def place_buy_order(symbol, quantity):
    """Place a market buy order."""
    order = client.order_market_buy(symbol=symbol, quantity=quantity)
    print("BUY order response:", order)
    return order

def place_sell_order(symbol, quantity):
    """Place a market sell order."""
    order = client.order_market_sell(symbol=symbol, quantity=quantity)
    print("SELL order response:", order)
    return order

def check_balance(asset=None):
    """Check account balance. If asset is given, return only that balance."""
    account = client.get_account()
    balances = account['balances']

    if asset:  # check specific asset
        for bal in balances:
            if bal['asset'] == asset.upper():
                free = float(bal['free'])
                locked = float(bal['locked'])
                print(f"{asset}: Free={free}, Locked={locked}")
                return {"free": free, "locked": locked}
        print(f"No {asset} balance found.")
        return None
    else:  # show all assets with non-zero balance
        print("Your balances:")
        for bal in balances:
            free = float(bal['free'])
            locked = float(bal['locked'])
            if free > 0 or locked > 0:
                print(f"{bal['asset']}: Free={free}, Locked={locked}")
        return balances

def trading_bot(symbol, buy_price_threshold, sell_price_threshold, quantity):
    """Simple trading bot: buys below threshold, sells above threshold."""
    in_position = False

    while True:
        current_price = get_current_price(symbol)
        print(f'Current price of {symbol}: {current_price}')

        if not in_position:
            if current_price < buy_price_threshold:
                print(f'Price is below {buy_price_threshold}, placing BUY order...')
                place_buy_order(symbol, quantity)
                in_position = True
        else:
            if current_price > sell_price_threshold:
                print(f'Price is above {sell_price_threshold}, placing SELL order...')
                place_sell_order(symbol, quantity)
                in_position = False

        time.sleep(3)  # Avoid API rate limits

if __name__ == "__main__":
    # Show balances before trading
    # check_balance()
    # check_balance("USDT")
    # check_balance("BTC")

    # Start the bot
    trading_bot(symbol, buy_price_threshold, sell_price_threshold, quantity)
