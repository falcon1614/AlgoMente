import ccxt.async_support as ccxt
import pandas as pd
import numpy as np
import asyncio
import websockets
import json
import logging
import os
import dotenv
import time
import math  # Added import for math.inf

logging.basicConfig(level=logging.INFO,format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)
dotenv.load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("SECRET_KEY")

SYMBOL1 = 'ACH/USDT'
SYMBOL2 = 'BTC/USDT'
WS_URL_1 = 'wss://fstream.binance.com/ws/alchusdt@depth10@100ms'
WS_URL_2 = 'wss://fstream.binance.com/ws/btcusdt@depth10@100ms'
RISK_AMOUNT     = 10.0      # USD risk per trade
LEVERAGE        = 2         # Changed to integer
LOOKBACK        = 500       # Lookback period (candles)
SIGMA_THRESHOLD = 1.0       # Std deviation threshold
ATR_PERIOD      = 14        # ATR calculation period
TP_MULTIPLIER   = 2.0       # Take Profit multiplier of ATR
SL_MULTIPLIER   = 1.0       # Stop Loss multiplier of ATR
FEE_RATE        = 0.0002    # Maker fee rate (0.02%)
MAX_POSITIONS   = 2         # Maximum open positions
CHECK_INTERVAL  = 0.1       # Interval for monitoring (seconds)
open_positions = []  # Fixed variable name (was open_Positions)

# Async function to fetch OHLCV data
# async def fetch_data(exchange, symbol: str, timeframe: str, limit: int = 100) -> pd.DataFrame:
#     try:
#         # Fetch OHLCV data
#         ohlcv = await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

#         # Convert to DataFrame
#         df = pd.DataFrame(
#             ohlcv,
#             columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
#         )

#         # Convert timestamp to datetime
#         df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

#         return df

#     except Exception as e:
#         logger.error(f"Error fetching data: {str(e)}")
#         return pd.DataFrame()


# ## Async function to fetch bid/ask quotes
async def fetch_quotes(exchange, symbol: str) -> tuple:
    try:
        # Fetch ticker data
        ticker = await exchange.fetch_ticker(symbol)

        # Check if bid and ask are not None
        bid = ticker.get('bid')
        ask = ticker.get('ask')

        if bid is None or ask is None:
            logger.warning(f"Missing bid/ask for {symbol}, using last price")
            last_price = ticker.get('last', 1.0)  # Default to 1.0 if last is also None
            return last_price, last_price

        # Return best bid and ask
        return bid, ask

    except Exception as e:
        logger.error(f"Error fetching quotes for {symbol}: {str(e)}")
        # Return safe defaults
        return 1.0, 1.0  # Using 1.0 as a safe default instead of math.inf
    
# Async function to fetch bid/ask quotes
async def fetch_quotes(exchange, symbol: str) -> tuple:
    try:
        # Fetch ticker data
        ticker = await exchange.fetch_ticker(symbol)

        # Return best bid and ask
        return ticker['bid'], ticker['ask']

    except Exception as e:
        logger.error(f"Error fetching quotes: {str(e)}")
        # Return safe defaults
        return 0.0, math.inf

# Function to calculate indicators
def calculate_indicators(df1: pd.DataFrame, df2: pd.DataFrame,
                         alch_price: float, btc_price: float) -> tuple:
    try:
        # Merge DataFrames on timestamp
        df = pd.DataFrame({
            'timestamp': df1['timestamp'],
            'alch': df1['close'],
            'btc': df2['close']
        })

        # Log prices
        df['log_alch'] = np.log(df['alch'])
        df['log_btc'] = np.log(df['btc'])

        # Returns
        df['returns_alch'] = df['log_alch'].diff()
        df['returns_btc'] = df['log_btc'].diff()

        # Correlation (beta coefficient)
        corr = df[['returns_alch', 'returns_btc']].corr()
        beta = corr.iloc[0, 1]

        # Spread
        df['spread'] = df['log_alch'] - beta * df['log_btc']

        # Rolling statistics
        df['mu'] = df['spread'].rolling(LOOKBACK).mean()
        df['sigma'] = df['spread'].rolling(LOOKBACK).std()

        # ATR calculation
        tr = pd.concat([
            df1['high'] - df1['low'],
            (df1['high'] - df1['close'].shift()).abs(),
            (df1['low'] - df1['close'].shift()).abs()
        ], axis=1).max(axis=1)

        df['atr'] = tr.rolling(ATR_PERIOD).mean()

        # Current spread (latest)
        current_spread = np.log(alch_price) - beta * np.log(btc_price)

        return df, current_spread

    except Exception as e:
        logger.error(f"Error calculating indicators: {str(e)}")
        return pd.DataFrame(), 0.0

# Function to generate trading signal
def get_signal(spread: float, mu: float, sigma: float) -> str:
    try:
        # Handle NaN values
        if pd.isna([spread, mu, sigma]).any():
            return "neutral"

        # Check conditions
        if spread < mu - SIGMA_THRESHOLD * sigma:
            return "bullish"   # Long ALCH, Short BTC
        elif spread > mu + SIGMA_THRESHOLD * sigma:
            return "bearish"   # Short ALCH, Long BTC
        else:
            return "neutral"

    except Exception as e:
        logger.error(f"Error in signal generation: {str(e)}")
        return "neutral"

# Manage open positions
async def manage_positions(exchange, symbol: str, current_price: float):
    """
    Manage open positions: check TP/SL and exit if conditions are met.
    """
    global open_positions
    positions_to_remove = []

    try:
        for pos in open_positions:
            if pos["symbol"] != symbol:
                continue

            entry_price = pos["entry_price"]
            qty = pos["quantity"]
            side = pos["side"]  # "long" or "short"
            tp_price = pos["tp_price"]
            sl_price = pos["sl_price"]

            # --- LONG position management ---
            if side == "long":
                if current_price >= tp_price:
                    logger.info(
                        f"[CHECKMARK] Long TP hit at {current_price:.2f}, "
                        f"Profit: {(current_price - entry_price) * qty:.2f} | "
                        f"LEVERAGE: {pos.get('leverage', 1)}"
                    )
                    await exchange.create_market_sell_order(symbol, qty)
                    positions_to_remove.append(pos)

                elif current_price <= sl_price:
                    logger.info(
                        f"[CROSSMARK] Long SL hit at {current_price:.2f}, "
                        f"Loss: {(entry_price - current_price) * qty:.2f}"
                    )
                    await exchange.create_market_sell_order(symbol, qty)
                    positions_to_remove.append(pos)

            # --- SHORT position management ---
            elif side == "short":
                if current_price <= tp_price:
                    logger.info(
                        f"[CHECKMARK] Short TP hit at {current_price:.2f}, "
                        f"Profit: {(entry_price - current_price) * qty:.2f} | "
                        f"LEVERAGE: {pos.get('leverage', 1)}"
                    )
                    await exchange.create_market_buy_order(symbol, qty)
                    positions_to_remove.append(pos)

                elif current_price >= sl_price:
                    logger.info(
                        f"[CROSSMARK] Short SL hit at {current_price:.2f}, "
                        f"Loss: {(current_price - entry_price) * qty:.2f}"
                    )
                    await exchange.create_market_buy_order(symbol, qty)
                    positions_to_remove.append(pos)

        # Remove closed positions
        open_positions = [pos for pos in open_positions if pos not in positions_to_remove]

    except Exception as e:
        logger.error(f"Error in managing positions: {str(e)}")

# Place order
async def place_order(exchange, signal: str, price: float, atr: float, symbol: str):
    """
    Places long or short order based on signal, sets TP/SL,
    and hedges with opposite BTC/USDT position.
    """
    try:
        # Limit number of positions
        if len(open_positions) >= MAX_POSITIONS:
            logger.info("Max positions reached, skipping new order")
            return

        # Position sizing
        qty = RISK_AMOUNT / price

        # --- LONG (Bullish) ---
        if signal == "bullish":
            order = await exchange.create_market_buy_order(
                symbol,
                qty,
                params={'leverage': LEVERAGE}
            )

            tp_price = price + TP_MULTIPLIER * atr
            sl_price = price - SL_MULTIPLIER * atr

            open_positions.append({
                "symbol": symbol,
                "side": "long",
                "entry_price": price,
                "quantity": qty,
                "tp_price": tp_price,
                "sl_price": sl_price
            })

            logger.info(
                f"[📈] Opened LONG at {price:.2f} | Qty: {qty:.4f} "
                f"| TP: {tp_price:.2f} | SL: {sl_price:.2f}"
            )

            # Hedge with SHORT on BTC/USDT
            btc_price = (await exchange.fetch_ticker(SYMBOL2))["last"]
            btc_qty = qty * price / btc_price
            await exchange.create_market_sell_order(
                SYMBOL2,
                btc_qty,
                params={'leverage': LEVERAGE}
            )

        # --- SHORT (Bearish) ---
        elif signal == "bearish":
            order = await exchange.create_market_sell_order(
                symbol,
                qty,
                params={'leverage': LEVERAGE}
            )

            tp_price = price - TP_MULTIPLIER * atr
            sl_price = price + SL_MULTIPLIER * atr

            open_positions.append({
                "symbol": symbol,
                "side": "short",
                "entry_price": price,
                "quantity": qty,
                "tp_price": tp_price,
                "sl_price": sl_price
            })

            logger.info(
                f"[📉] Opened SHORT at {price:.2f} | Qty: {qty:.4f} "
                f"| TP: {tp_price:.2f} | SL: {sl_price:.2f}"
            )

            # Hedge with LONG on BTC/USDT
            btc_price = (await exchange.fetch_ticker(SYMBOL2))["last"]
            btc_qty = qty * price / btc_price
            await exchange.create_market_buy_order(
                SYMBOL2,
                btc_qty,
                params={'leverage': LEVERAGE}
            )

    except Exception as e:
        logger.error(f"Error placing order: {str(e)}")

# async def main():
#     try:
#         # Initialize exchange for Binance USDT Futures
#         exchange = ccxt.binanceusdm({
#             "apiKey": API_KEY,
#             "secret": API_SECRET,
#             "enableRateLimit": True,
#             "options": {
#                 "defaultType": "future"
#             }
#         })

#         await exchange.load_markets()

#         # Use the correct symbol format (without slash)
#         symbol1_id = exchange.market(SYMBOL1)['id']  # This will be 'ACHUSDT'
#         symbol2_id = exchange.market(SYMBOL2)['id']  # This will be 'BTCUSDT'

#         # Set leverage using the correct symbol format
#         await exchange.set_leverage(LEVERAGE, symbol1_id)
#         await exchange.set_leverage(LEVERAGE, symbol2_id)

#         # Connect to both websocket feeds
#         async with websockets.connect(WS_URL_1) as ws1, websockets.connect(WS_URL_2) as ws2:
#             while True:
#                 try:
#                     # Fetch OHLCV data
#                     df1 = await fetch_data(exchange, SYMBOL1, "1m", 500)
#                     df2 = await fetch_data(exchange, SYMBOL2, "1m", 500)

#                     # Fetch best bid/ask
#                     alch_bid, alch_ask = await fetch_quotes(exchange, SYMBOL1)
#                     btc_bid, btc_ask = await fetch_quotes(exchange, SYMBOL2)

#                     if df1.empty or df2.empty:
#                         await asyncio.sleep(CHECK_INTERVAL)
#                         continue

#                     # Mid prices
#                     alch_price = (alch_bid + alch_ask) / 2
#                     btc_price = (btc_bid + btc_ask) / 2

#                     # Indicators
#                     df, spread = calculate_indicators(df1, df2, alch_price, btc_price)
#                     mu = df["mu"].iloc[-1]
#                     sigma = df["sigma"].iloc[-1]
#                     atr = df["atr"].iloc[-1]

#                     # Trading signal
#                     signal = get_signal(spread, mu, sigma)

#                     logger.info(
#                         f"ALCH Price: {alch_price:.2f} | Spread: {spread:.4f} | "
#                         f"Signal: {signal}"
#                     )

#                     # Execute order if signal exists
#                     if signal in ["bullish", "bearish"]:
#                         await place_order(exchange, signal, alch_price, atr, SYMBOL1)

#                     # Manage open positions
#                     await manage_positions(exchange, SYMBOL1, alch_price)

#                     await asyncio.sleep(CHECK_INTERVAL)

#                 except Exception as e:
#                     logger.error(f"Error in main loop: {str(e)}")
#                     await asyncio.sleep(CHECK_INTERVAL)

#     except Exception as e:
#         logger.error(f"Error initializing exchange: {str(e)}")

#     finally:
#         await exchange.close()

async def main():
    try:
        # Initialize exchange for Binance USDT Futures
        exchange = ccxt.binanceusdm({
            "apiKey": API_KEY,
            "secret": API_SECRET,
            "enableRateLimit": True,
            "options": {
                "defaultType": "future"
            }
        })

        await exchange.load_markets()

        # Use the correct symbol format (without slash)
        symbol1_id = exchange.market(SYMBOL1)['id']  # This will be 'ACHUSDT'
        symbol2_id = exchange.market(SYMBOL2)['id']  # This will be 'BTCUSDT'

        # Set leverage using the correct symbol format
        await exchange.set_leverage(LEVERAGE, symbol1_id)
        await exchange.set_leverage(LEVERAGE, symbol2_id)

        # Connect to both websocket feeds
        async with websockets.connect(WS_URL_1) as ws1, websockets.connect(WS_URL_2) as ws2:
            while True:
                try:
                    # Fetch OHLCV data
                    df1 = await fetch_data(exchange, SYMBOL1, "1m", 500)
                    df2 = await fetch_data(exchange, SYMBOL2, "1m", 500)

                    # Fetch best bid/ask
                    alch_bid, alch_ask = await fetch_quotes(exchange, SYMBOL1)
                    btc_bid, btc_ask = await fetch_quotes(exchange, SYMBOL2)

                    # Debug logging
                    logger.info(f"ALCH bid: {alch_bid}, ask: {alch_ask}")
                    logger.info(f"BTC bid: {btc_bid}, ask: {btc_ask}")

                    if df1.empty or df2.empty:
                        logger.warning("Empty DataFrame, skipping iteration")
                        await asyncio.sleep(CHECK_INTERVAL)
                        continue

                    # Check if any price is None
                    if any(x is None for x in [alch_bid, alch_ask, btc_bid, btc_ask]):
                        logger.warning("None value in prices, skipping iteration")
                        await asyncio.sleep(CHECK_INTERVAL)
                        continue

                    # Mid prices
                    alch_price = (alch_bid + alch_ask) / 2
                    btc_price = (btc_bid + btc_ask) / 2

                    # Indicators
                    df, spread = calculate_indicators(df1, df2, alch_price, btc_price)

                    # Check if indicators calculation was successful
                    if df.empty:
                        logger.warning("Empty indicators DataFrame, skipping iteration")
                        await asyncio.sleep(CHECK_INTERVAL)
                        continue

                    mu = df["mu"].iloc[-1]
                    sigma = df["sigma"].iloc[-1]
                    atr = df["atr"].iloc[-1]

                    # Trading signal
                    signal = get_signal(spread, mu, sigma)

                    logger.info(
                        f"ALCH Price: {alch_price:.2f} | Spread: {spread:.4f} | "
                        f"Signal: {signal}"
                    )

                    # Execute order if signal exists
                    if signal in ["bullish", "bearish"]:
                        await place_order(exchange, signal, alch_price, atr, SYMBOL1)

                    # Manage open positions
                    await manage_positions(exchange, SYMBOL1, alch_price)

                    await asyncio.sleep(CHECK_INTERVAL)

                except Exception as e:
                    logger.error(f"Error in main loop: {str(e)}", exc_info=True)
                    await asyncio.sleep(CHECK_INTERVAL)

    except Exception as e:
        logger.error(f"Error initializing exchange: {str(e)}", exc_info=True)

    finally:
        await exchange.close()

if __name__ == "__main__":
    asyncio.run(main())
