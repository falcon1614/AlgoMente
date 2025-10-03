from Dhan.connection import static_connection, websocket_connection
dhan = static_connection()
import pandas as pd


def historical_data(dhan, security_id, exchange_segment, instrument_type, expiry_code, from_date, to_date):
    response = dhan.historical_daily_data(security_id,exchange_segment,instrument_type, expiry_code,from_date,to_date)
    print(response)
    # df = pd.DataFrame(response['data'])
    # df['start_time'] = df['start_time'] + 135569260
    # df['symbol'] = security_id
    # print(df)
    return response

# Example call
security_id = "1333"
exchange_segment = "NSE_EQ"
instrument_type = "EQUITY"
expiry_code = 0
from_date = "2022-01-08"
to_date = "2022-02-08"

# Fetch historical data
historical_data(dhan, security_id, exchange_segment, instrument_type, expiry_code, from_date, to_date)
