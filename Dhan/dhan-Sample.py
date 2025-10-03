from dhanhq import dhanhq
import dotenv
import os
# Load environment variables from .env file
dotenv.load_dotenv()
# Get values from .env file
CLIENT_ID = os.getenv("CLIENT_ID")
API_TOKENS = os.getenv("API_TOKENS")
# Initialize DhanHQ
dhan = dhanhq(CLIENT_ID, API_TOKENS)
# ******************************************************************* START **********************************************************
# ************************************************************************************************************************************
import pandas as pd
# ***********************************************************************************************************************************
def get_holding(dhan):
    data_holding = dhan.get_holdings()
    holdings = pd.DataFrame(data_holding)
    return holdings

def get_positions(dhan):
    data_position = dhan.get_positions()
    positions = pd.DataFrame(data_position)
    return positions

def get_exchange(dhan,exchange):
    if exchange == "BSE":
        return dhan.BSE
    elif exchange == "NSE":
        return dhan.NSE
    elif exchange == "MCX":
        return dhan.MCX

def get_side(dhan,side):
    if side == "BUY":
        return dhan.BUY
    if side == "SELL":
        return dhan.SELL

def get_order_type(dhan,order_type):
    if order_type == "MARKET":
        return dhan.MARKET
    if order_type == "LIMIT":
        return dhan.LIMIT

def place_order(dhan, symbol, exchange, side, quantity, order_type, price):
    exchange_segment = get_exchange(dhan,exchange)
    side = get_side(dhan,side)
    order_type = get_order_type(dhan,order_type)
    order_id = dhan.place_order(security_id=symbol,exchange_segment=get_exchange,transaction_type=side,quantity=quantity,order_type=order_type,product_type=dhan.INTRA,price=price)
    return order_id

def get_orders(dhan):
    data = dhan.get_order_list()
    positions = pd.DataFrame(data['data'])
    print(positions)
    return

# Call the function
my_holdings = get_holding(dhan)
my_positions = get_positions(dhan)
print(my_holdings)
print(my_positions)
# get_orders()

# Place orders
# symbol = 14254
# exchange = "NSE"
# side = "BUY"
# quantity = 1
# order_type = "BUY"
# price = 220
# place_order(dhan, symbol, exchange, side, quantity, order_type, price)
