from dhanhq import DhanHQ
import os
import dotenv

# Load credentials
dotenv.load_dotenv()
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")

# Initialize client (v2.1.0 requires only access token)
dhan = DhanHQ(ACCESS_TOKEN)

# Define parameters
security_id = "1333"          # Example Reliance
exchange_segment = "NSE_EQ"   # Exchange segment
instrument_type = "EQUITY"    # type of instrument
expiry_code = 0               # 0 for non-derivatives

from_date = "2025-09-01"
to_date   = "2025-09-10"

# Fetch daily OHLCV
daily = dhan.historical_daily_data(
    security_id=security_id,
    exchange_segment=exchange_segment,
    instrument=instrument_type,
    expiry_code=expiry_code,
    from_date=from_date,
    to_date=to_date
)

print("Daily OHLCV:")
for i in range(len(daily["open"])):
    print({
        "timestamp": daily["timestamp"][i],
        "open": daily["open"][i],
        "high": daily["high"][i],
        "low": daily["low"][i],
        "close": daily["close"][i],
        "volume": daily["volume"][i]
    })

# Fetch intraday OHLCV
intraday = dhan.intraday_minute_data(
    security_id=security_id,
    exchange_segment=exchange_segment,
    instrument=instrument_type,
    interval=1,
    from_date=f"{from_date} 09:15:00",
    to_date=f"{to_date} 15:30:00"
)

print("\nIntraday OHLCV:")
for i in range(len(intraday["open"])):
    print({
        "timestamp": intraday["timestamp"][i],
        "open": intraday["open"][i],
        "high": intraday["high"][i],
        "low": intraday["low"][i],
        "close": intraday["close"][i],
        "volume": intraday["volume"][i]
    })
