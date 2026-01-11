import plotly.graph_objects as go
from plotly.subplots import make_subplots

def plot_price_history(price_series, ticker, title, lev_series=None, lev_name=None):
    """绘制标的股价原始走势图 (支持叠加杠杆模拟走势)"""
    fig = go.Figure()
    
    # 1. 原始股价
    fig.add_trace(go.Scatter(
        x=price_series.index, 
        y=price_series, 
        name=f"{ticker} 原价", 
        line=dict(color='#1e293b', width=1.5)
    ))
    
    # 2. 杠杆模拟股价
    if lev_series is not None and lev_name is not None:
        fig.add_trace(go.Scatter(
            x=lev_series.index, 
            y=lev_series, 
            name=f"{lev_name} 模拟价", 
            line=dict(color='#ef4444', width=1, dash='dot')
        ))
    
    fig.update_layout(
        title=f"📈 {title}",
        yaxis_title="Price (USD)",
        yaxis_type="log",
        height=350,
        hovermode="x unified",
        margin=dict(l=0, r=0, t=40, b=0),
        legend=dict(orientation="h", y=1.05, x=1)
    )
    return fig

def plot_performance_comparison(base_series, lev_series, base_name, lev_name):
    """绘制一次性投入净值对比"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=base_series.index, y=base_series, name=base_name, line=dict(color='gray', width=1)))
    fig.add_trace(go.Scatter(x=lev_series.index, y=lev_series, name=lev_name, line=dict(color='#3b82f6', width=2)))
    
    fig.update_layout(
        title="📊 一次性投入资金走势对比 (Normalized)", 
        yaxis_type="log", 
        height=400, 
        hovermode="x unified",
        margin=dict(t=40, b=0)
    )
    return fig

def plot_sensitivity_analysis(scan_df, current_lev, current_metric, best_sharpe_row):
    """绘制一次性投入敏感性分析 (双轴)"""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    fig.add_trace(go.Scatter(x=scan_df['lev'], y=scan_df['cagr'], name='年化收益 (CAGR)', line=dict(color='green')), secondary_y=False)
    fig.add_trace(go.Scatter(x=scan_df['lev'], y=scan_df['sharpe'], name='夏普比率 (Sharpe)', line=dict(color='orange', dash='dot')), secondary_y=True)
    
    fig.add_trace(go.Scatter(x=[current_lev], y=[current_metric], mode='markers', marker=dict(size=12, color='blue'), name='当前设置'), secondary_y=False)
    fig.add_trace(go.Scatter(x=[best_sharpe_row['lev']], y=[best_sharpe_row['sharpe']], mode='markers', marker=dict(size=14, symbol='star', color='red'), name='最优夏普'), secondary_y=True)
    
    fig.update_layout(title="📉 杠杆敏感性分析 (收益 vs 风险)", height=400, hovermode="x unified", legend=dict(orientation="h", y=1.05))
    fig.update_yaxes(title_text="CAGR", tickformat=".0%", secondary_y=False)
    fig.update_yaxes(title_text="Sharpe Ratio", secondary_y=True)
    return fig

def plot_dca_curve(lev_val, base_val, invested, lev_name):
    """绘制定投资产增长图"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=invested.index, y=invested, name="累计投入本金", 
        line=dict(color='black', dash='dash', width=1), 
        fill='tozeroy', fillcolor='rgba(200,200,200,0.1)'
    ))
    fig.add_trace(go.Scatter(x=base_val.index, y=base_val, name="基准市值 (1x)", line=dict(color='gray', width=1)))
    fig.add_trace(go.Scatter(x=lev_val.index, y=lev_val, name=lev_name, line=dict(color='#ef4444', width=2.5)))
    
    fig.update_layout(
        title="📅 定投账户资产增长曲线", 
        height=450, 
        hovermode="x unified", 
        yaxis_title="资产总值 (USD)",
        margin=dict(t=40, b=0)
    )
    return fig

def plot_dca_sensitivity(scan_df, current_lev, current_ret, best_row, best_sharpe_row):
    """
    [更新] 绘制定投敏感性图 (双轴：收益率 + 夏普)
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # 1. 收益率曲线 (左轴)
    fig.add_trace(go.Scatter(
        x=scan_df['lev'], y=scan_df['return_pct'], 
        name="定投总收益率", 
        line=dict(color='#8b5cf6', width=3)
    ), secondary_y=False)
    
    # 2. 夏普比率曲线 (右轴) - [新增]
    fig.add_trace(go.Scatter(
        x=scan_df['lev'], y=scan_df['sharpe'], 
        name="夏普比率 (Underlying)", 
        line=dict(color='orange', width=2, dash='dot')
    ), secondary_y=True)
    
    # 标记: 当前设置
    fig.add_trace(go.Scatter(
        x=[current_lev], y=[current_ret], 
        mode='markers', marker=dict(size=12, color='blue'), 
        name="当前设置"
    ), secondary_y=False)
    
    # 标记: 最佳收益
    fig.add_trace(go.Scatter(
        x=[best_row['lev']], y=[best_row['return_pct']], 
        mode='markers', marker=dict(size=14, symbol='star', color='gold'), 
        name=f"最佳收益 ({best_row['lev']:.1f}x)"
    ), secondary_y=False)

    # 标记: 最佳夏普
    fig.add_trace(go.Scatter(
        x=[best_sharpe_row['lev']], y=[best_sharpe_row['sharpe']], 
        mode='markers', marker=dict(size=14, symbol='triangle-up', color='red'), 
        name=f"最佳夏普 ({best_sharpe_row['lev']:.1f}x)"
    ), secondary_y=True)
    
    fig.update_layout(
        title="📉 定投敏感性分析 (收益 vs 夏普)", 
        xaxis_title="杠杆倍数", 
        height=400,
        hovermode="x unified",
        legend=dict(orientation="h", y=1.05, x=1)
    )
    fig.update_yaxes(title_text="定投总收益率 (%)", tickformat=".0%", secondary_y=False)
    fig.update_yaxes(title_text="Sharpe Ratio", secondary_y=True)
    
    return fig