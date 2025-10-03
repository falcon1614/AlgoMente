import pandas as pd

def get_instrument_token():
    df = pd.read_csv(r'../data/api-scrip-master.csv')
    data_dict = {}
    for index, row, in df.iterrows():
        trading_symbol = row['SEM_TRADING_SYMBOL']
        exm_exch_id = row['SEM_EXM_EXCH_ID']
        if trading_symbol not in data_dict:
            data_dict[trading_symbol] = {}
        data_dict[trading_symbol][exm_exch_id] = row.to_dict()
    return data_dict

token_dict = get_instrument_token()

# Function to get the symbol name
def get_symbol_name(symbol, expiry, strike, strike_type):
    # Correct the string formatting with f-strings
    instrument = f"{symbol}--{expiry}--{strike}--{strike_type}"
    return instrument


# Define symbol, expiry, strike, and strike_type
symbol = 'FIWIFTY'
expiry = 'Dec2023'
strike = 21750
strike_type = 'PE'

# Get the instrument name using the function
instrument = get_symbol_name(symbol, expiry, strike, strike_type)

# Print the token_dict to check its structure
print(instrument)
print(token_dict[instrument])
print(token_dict[instrument]['NSE'])
print(token_dict[instrument]['NSE']['SEM_LOT_UNITS'])
print(token_dict[instrument]['NSE']['SEM_SMST_SECURITY_ID'])
