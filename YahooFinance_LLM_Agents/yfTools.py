# The historical live prototype can authenticate/call tools at import or run
# time. The new fixture runner never imports it. Require deliberate opt-in.
import os as _live_os
if _live_os.environ.get("AI_AGENTIC_ENABLE_LIVE") != "1":
    _message = "Legacy live prototype disabled. Use agentic-workflows demo; review and authorize provider access before enabling live code."
    if __name__ == "__main__":
        raise SystemExit(_message)
    raise RuntimeError(_message)

import yfinance as yf
import pprint as pp

def get_stock_news(a:str) -> dict:
    """Get full news about given company"""
    ticker = yf.Ticker(a)
    info = ticker.news
    # pp.pprint(str(info))
    print(type(info))
    # print (a)
    news=()
    aa={}
    for l in range(len(info)):
        try:
            aa[f"News no {l+1}"] =info[l]["content"]["summary"]
        except Exception as e :
            pass
    return aa
print(get_stock_news("MSFT"))
