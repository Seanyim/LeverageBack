import yfinance as yf
import random
import time
import pandas as pd
import os
import requests

class RobustDataFetcher:
    def __init__(self, proxy_list=None, max_retries=5):
        self.proxy_list = proxy_list if proxy_list else []
        self.max_retries = max_retries

    def _set_proxy_env(self, proxy_dict):
        """环境变量设置代理"""
        if not proxy_dict:
            os.environ.pop('HTTP_PROXY', None)
            os.environ.pop('HTTPS_PROXY', None)
            return
        
        http_proxy = proxy_dict.get('http') or proxy_dict.get('https')
        https_proxy = proxy_dict.get('https') or proxy_dict.get('http')
        
        if http_proxy:
            os.environ['HTTP_PROXY'] = http_proxy
        if https_proxy:
            os.environ['HTTPS_PROXY'] = https_proxy

    def fetch_history(self, ticker_symbol, period="10y"):
        """
        获取历史数据
        注意：这里我们强制 auto_adjust=False，以便同时获取 'Close' (不复权) 和 'Adj Close' (前复权)
        后续的复权逻辑交给 app.py 处理
        """
        print(f"🔄 开始获取 {ticker_symbol} 数据 (Period: {period})...")
        
        for attempt in range(self.max_retries):
            try:
                # 1. 设置代理
                if self.proxy_list:
                    self._set_proxy_env(random.choice(self.proxy_list))
                else:
                    self._set_proxy_env(None)
                
                if attempt > 0:
                    time.sleep(2 ** (attempt - 1))

                # 2. 获取数据 (关键：auto_adjust=False)
                ticker = yf.Ticker(ticker_symbol)
                hist = ticker.history(period=period, auto_adjust=False)

                # 3. 验证
                if hist is None or hist.empty:
                    raise ValueError("Empty Data")
                
                # 4. 数据清洗与计算
                # 计算 'Return'：优先使用 Adj Close 计算真实的收益率
                # 只有当 Adj Close 不存在时才用 Close (极少情况)
                if 'Adj Close' in hist.columns:
                    hist['Return'] = hist['Adj Close'].pct_change()
                    # 确保 Close 存在 (用于不复权显示)
                    if 'Close' not in hist.columns:
                        hist['Close'] = hist['Adj Close']
                else:
                    hist['Return'] = hist['Close'].pct_change()
                    hist['Adj Close'] = hist['Close']

                hist.dropna(inplace=True)
                
                print(f"✅ 成功获取 {ticker_symbol}: {len(hist)} 条记录")
                self._set_proxy_env(None) 
                return hist

            except Exception as e:
                print(f"⚠️ 尝试 {attempt+1} 失败: {str(e)}")
                time.sleep(1)
                if attempt == self.max_retries - 1:
                    self._set_proxy_env(None)
                    return pd.DataFrame()
        
        self._set_proxy_env(None)
        return pd.DataFrame()

# --- 代理配置 (请根据实际情况修改) ---
proxies = [
    {'http': 'http://127.0.0.1:10808', 'https': 'http://127.0.0.1:10808'},
]
# proxies = [] # 如果直连，请取消注释此行

data_engine = RobustDataFetcher(proxy_list=proxies)