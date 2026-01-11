import numpy as np
import pandas as pd

# --- 通用指标 ---
def calculate_metrics_detailed(returns, risk_free_rate=0.03):
    """计算一次性投入的核心指标"""
    if len(returns) == 0: return {}
    
    total_return = (1 + returns).prod() - 1
    days = len(returns)
    cagr = (1 + total_return) ** (252 / days) - 1
    
    daily_std = returns.std()
    volatility = daily_std * np.sqrt(252)
    
    sharpe = (cagr - risk_free_rate) / volatility if volatility != 0 else 0
    
    cum = (1 + returns).cumprod()
    mdd = cum.div(cum.cummax()).sub(1).min()
    
    return {
        'total_return': total_return,
        'cagr': cagr,
        'volatility': volatility,
        'sharpe': sharpe,
        'mdd': mdd,
        'days': days
    }

# --- 定投核心逻辑 ---
def calculate_dca_curve(daily_returns, freq='M', amount=1000):
    """计算定投资金曲线"""
    freq_map = 'W' if 'Week' in freq else 'M'
    
    if freq_map == 'W':
        weeks = daily_returns.index.isocalendar().week
        mask = weeks != np.roll(weeks, 1)
    else:
        months = daily_returns.index.month
        mask = months != np.roll(months, 1)
    
    is_dca_day = pd.Series(mask, index=daily_returns.index)
    is_dca_day.iloc[0] = True 

    balances = np.zeros(len(daily_returns))
    invested = np.zeros(len(daily_returns))
    
    curr_bal = 0
    curr_inv = 0
    rets = daily_returns.values
    dca_flags = is_dca_day.values 
    
    for i in range(len(daily_returns)):
        if dca_flags[i]:
            curr_bal += amount
            curr_inv += amount
        
        curr_bal *= (1 + rets[i])
        balances[i] = curr_bal
        invested[i] = curr_inv
        
    return pd.Series(balances, index=daily_returns.index), pd.Series(invested, index=daily_returns.index)

def calculate_dca_metrics_detailed(daily_returns, freq, amount, rf_rate=0.03):
    """
    [更新] 计算定投详细指标 (加入夏普计算)
    注意: 定投的夏普通常指'底层策略'的夏普，因为资金利用率是动态的。
    这里我们计算底层策略的 Sharpe 作为定投质量的参考。
    """
    val_series, inv_series = calculate_dca_curve(daily_returns, freq, amount)
    
    final_val = val_series.iloc[-1]
    total_inv = inv_series.iloc[-1]
    abs_return = (final_val - total_inv) / total_inv if total_inv > 0 else 0
    
    # 计算底层策略的夏普
    strat_metrics = calculate_metrics_detailed(daily_returns, rf_rate)
    sharpe = strat_metrics['sharpe']
    
    return {
        'final_val': final_val,
        'total_inv': total_inv,
        'abs_return': abs_return,
        'sharpe': sharpe, # [新增]
        'series_val': val_series,
        'series_inv': inv_series
    }

# --- 敏感性扫描 ---
def perform_sensitivity_scan(adj_daily_ret, cost_rate, rf_rate, scan_range=(0.1, 5.0, 50)):
    """一次性投入扫描"""
    scan_levs = np.linspace(*scan_range)
    results = []
    
    for l in scan_levs:
        c = max(0, l - 1) * cost_rate / 252
        r = (adj_daily_ret * l) - c
        m = calculate_metrics_detailed(r, rf_rate)
        if m:
            m['lev'] = l
            results.append(m)
            
    df = pd.DataFrame(results)
    best_cagr = df.loc[df['cagr'].idxmax()]
    best_sharpe = df.loc[df['sharpe'].idxmax()]
    
    return df, best_cagr, best_sharpe

def perform_dca_sensitivity_scan(adj_daily_ret, cost_rate, freq, amount, rf_rate, scan_range=(0.1, 5.0, 30)):
    """定投扫描"""
    scan_levs = np.linspace(*scan_range)
    results = []
    
    for l in scan_levs:
        # 1. 底层策略
        c = max(0, l - 1) * cost_rate / 252
        r_strat = (adj_daily_ret * l) - c
        
        # 2. 定投计算 (现在包含了 sharpe)
        dca_m = calculate_dca_metrics_detailed(r_strat, freq, amount, rf_rate)
        
        results.append({
            'lev': l,
            'return_pct': dca_m['abs_return'],
            'final_val': dca_m['final_val'],
            'sharpe': dca_m['sharpe'] # [新增] 
        })
        
    df = pd.DataFrame(results)
    best_ret = df.loc[df['return_pct'].idxmax()]
    best_sharpe = df.loc[df['sharpe'].idxmax()]
    
    return df, best_ret, best_sharpe