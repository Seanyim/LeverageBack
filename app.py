import streamlit as st
import pandas as pd
from data_engine import data_engine
# 导入模块
from modules import calculations as calc
from modules import visualization as viz
from modules import styles
from modules import ai_advisor

# --- 初始化 ---
st.set_page_config(page_title="ProQuant v14 (Unified Metrics)", layout="wide", page_icon="⚡")
styles.apply_custom_css()

@st.cache_data(ttl=3600)
def load_data(ticker, period):
    return data_engine.fetch_history(ticker, period)

# --- 侧边栏 ---
st.sidebar.header("⚙️ 1. 核心参数")
ticker = st.sidebar.text_input("标的代码", value="QQQ")
period = st.sidebar.selectbox("回测周期", ["1y", "3y", "5y", "10y", "max"], index=2)
adj_mode = st.sidebar.radio("股价复权模式", ["前复权 (Forward)", "后复权 (Back)", "不复权 (Raw)"], help="前复权: 默认推荐，消除拆股影响")

st.sidebar.divider()
st.sidebar.header("🧪 2. 杠杆配置")
vol_multiplier = st.sidebar.slider("波动率系数", 0.5, 3.0, 1.0, 0.1)
leverage = st.sidebar.slider("目标杠杆", 0.0, 5.0, 2.0, 0.1)
cost_rate = st.sidebar.number_input("融资成本 (%)", value=6.0, step=0.5) / 100

st.sidebar.divider()
st.sidebar.header("💰 3. 定投配置")
dca_freq = st.sidebar.selectbox("定投频率", ["月定投 (Month)", "周定投 (Week)"])
dca_amount = st.sidebar.number_input("单次投入金额", value=1000, step=100)
rf_rate = 0.03

# --- 主逻辑 ---
st.title(f"⚡ {ticker} 深度回测系统 Pro v14.0")

if ticker:
    with st.spinner("正在计算..."):
        df = load_data(ticker, period)

    if df is not None and not df.empty:
        # 数据准备
        real_returns = df['Return']
        if "前复权" in adj_mode:
            display_price = df['Adj Close']
            price_title = "前复权 (Adj Close)"
        elif "不复权" in adj_mode:
            display_price = df['Close']
            price_title = "不复权 (Raw Close)"
            st.warning("⚠️ 警告：不复权模式含拆股缺口，策略计算仍基于复权收益率。")
        else: # 后复权
            initial_raw = df['Close'].iloc[0]
            display_price = initial_raw * (1 + real_returns).cumprod()
            display_price.iloc[0] = initial_raw
            price_title = "后复权 (Back Adj)"

        # 策略计算
        adj_daily_ret = real_returns * vol_multiplier
        adj_daily_ret = adj_daily_ret.clip(lower=-0.99)
        
        borrow_ratio = max(0, leverage - 1)
        daily_cost = (borrow_ratio * cost_rate) / 252
        lev_daily_ret = (adj_daily_ret * leverage) - daily_cost
        
        # 计算杠杆模拟股价
        lev_sim_price = display_price.iloc[0] * (1 + lev_daily_ret).cumprod()

        # Tab 布局
        tab_lump, tab_dca = st.tabs(["🚀 一次性投入 (Lump Sum)", "📅 定期定额 (DCA)"])

        # ==================== TAB 1: 一次性投入 ====================
        with tab_lump:
            col_l1, col_l2 = st.columns([1, 1])
            
            # 股价原始走势
            st.plotly_chart(
                viz.plot_price_history(
                    display_price, ticker, f"{ticker} 股价走势 ({price_title})",
                    lev_series=lev_sim_price, lev_name=f"{leverage}x 模拟"
                ), 
                use_container_width=True,
                key="price_chart_lump"
            )

            # 1. 策略计算 (基准 10k)
            start_val = 10000
            lev_curve = start_val * (1 + lev_daily_ret).cumprod()
            base_curve = start_val * (1 + adj_daily_ret).cumprod()
            
            st.plotly_chart(
                viz.plot_performance_comparison(
                    base_curve, lev_curve, 
                    f"基准 (1x)", f"策略 ({leverage}x)"
                ), 
                use_container_width=True,
                key="perf_chart_lump"
            )
            
            # 2. 扫描与指标
            scan_df, best_cagr_row, best_sharpe_row = calc.perform_sensitivity_scan(adj_daily_ret, cost_rate, rf_rate)
            current_metrics = calc.calculate_metrics_detailed(lev_daily_ret, rf_rate)
            
            # [新增] 计算 Tab1 各方案的终值 (基于 10k)
            curr_final = start_val * (1 + current_metrics['total_return'])
            best_cagr_final = start_val * (1 + best_cagr_row['total_return'])
            best_sharpe_final = start_val * (1 + best_sharpe_row['total_return'])

            # 3. 数学透视
            st.markdown("### 🧬 策略数学透视")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.info("🔹 当前设置")
                st.metric("杠杆", f"{leverage}x")
                st.metric("预期终值 (10k起)", f"${curr_final:,.0f}") # [新增]
                styles.render_lump_math_box(current_metrics, "当前策略", rf_rate)
            with c2:
                st.success("💰 最大收益")
                st.metric("推荐杠杆", f"{best_cagr_row['lev']:.1f}x")
                st.metric("预期终值 (10k起)", f"${best_cagr_final:,.0f}") # [新增]
                styles.render_lump_math_box(best_cagr_row.to_dict(), "Max Return", rf_rate)
            with c3:
                st.warning("⚖️ 稳健投资")
                st.metric("推荐杠杆", f"{best_sharpe_row['lev']:.1f}x")
                st.metric("预期终值 (10k起)", f"${best_sharpe_final:,.0f}") # [新增]
                styles.render_lump_math_box(best_sharpe_row.to_dict(), "Max Sharpe", rf_rate)

            # 4. 敏感性图
            st.plotly_chart(
                viz.plot_sensitivity_analysis(scan_df, leverage, current_metrics['cagr'], best_sharpe_row), 
                use_container_width=True,
                key="sens_chart_lump"
            )
            
            st.markdown("### 🤖 AI 深度分析")
            prompt = ai_advisor.generate_professional_prompt_lump(ticker, {'period':period, 'leverage':leverage, 'cost_rate':cost_rate, 'rf':rf_rate}, current_metrics, best_sharpe_row, best_cagr_row)
            st.code(prompt, language="markdown")

        # ==================== TAB 2: 定期定额 (DCA) ====================
        with tab_dca:
            freq_code = 'W' if 'Week' in dca_freq else 'M'
            
            # 股价原始走势
            st.plotly_chart(
                viz.plot_price_history(
                    display_price, ticker, f"{ticker} 股价走势 ({price_title})",
                    lev_series=lev_sim_price, lev_name=f"{leverage}x 模拟"
                ), 
                use_container_width=True,
                key="price_chart_dca"
            )

            # 1. 计算当前 DCA
            dca_current = calc.calculate_dca_metrics_detailed(lev_daily_ret, freq_code, dca_amount, rf_rate)
            dca_base = calc.calculate_dca_metrics_detailed(adj_daily_ret, freq_code, dca_amount, rf_rate)
            
            # 2. 扫描 DCA 最优解
            dca_scan_df, best_dca_ret, best_dca_sharpe = calc.perform_dca_sensitivity_scan(
                adj_daily_ret, cost_rate, freq_code, dca_amount, rf_rate
            )
            
            # 构造数据包
            dca_best_ret_metrics = {
                'final_val': best_dca_ret['final_val'],
                'total_inv': dca_current['total_inv'],
                'abs_return': best_dca_ret['return_pct'],
                'sharpe': best_dca_ret['sharpe'],
                'series_inv': dca_current['series_inv']
            }
            dca_best_sharpe_metrics = {
                'final_val': best_dca_sharpe['final_val'],
                'total_inv': dca_current['total_inv'],
                'abs_return': best_dca_sharpe['return_pct'],
                'sharpe': best_dca_sharpe['sharpe'],
                'series_inv': dca_current['series_inv']
            }

            # 3. 策略走势图
            st.plotly_chart(
                viz.plot_dca_curve(
                    dca_current['series_val'], dca_base['series_val'], dca_current['series_inv'], 
                    f"策略 ({leverage}x)"
                ), 
                use_container_width=True,
                key="perf_chart_dca"
            )

            # 4. DCA 数学透视
            st.markdown("### 🧬 定投数学透视 (Mathematical Insight)")
            c1, c2, c3 = st.columns(3)
            
            with c1:
                st.info("🔹 当前设置")
                st.metric("杠杆", f"{leverage}x")
                st.metric("预期终值", f"${dca_current['final_val']:,.0f}") # [统一]
                styles.render_dca_math_box(dca_current, "当前定投", rf_rate)
                
            with c2:
                st.success("💰 最大收益")
                st.metric("推荐杠杆", f"{best_dca_ret['lev']:.1f}x")
                st.metric("预期终值", f"${dca_best_ret_metrics['final_val']:,.0f}", delta=f"{dca_best_ret_metrics['abs_return']-dca_current['abs_return']:.1%}") # [统一]
                styles.render_dca_math_box(dca_best_ret_metrics, "Max Return DCA", rf_rate)
                
            with c3:
                st.warning("⚖️ 稳健投资 (基于夏普)")
                st.metric("推荐杠杆", f"{best_dca_sharpe['lev']:.1f}x")
                st.metric("预期终值", f"${dca_best_sharpe_metrics['final_val']:,.0f}") # [统一]
                styles.render_dca_math_box(dca_best_sharpe_metrics, "Robust DCA", rf_rate)

            # 5. 敏感性图 (双轴)
            st.plotly_chart(
                viz.plot_dca_sensitivity(dca_scan_df, leverage, dca_current['abs_return'], best_dca_ret, best_dca_sharpe), 
                use_container_width=True,
                key="sens_chart_dca"
            )
            
            st.markdown("### 🤖 AI 定投深度分析")
            dca_params = {'freq': dca_freq, 'amount': dca_amount, 'leverage': leverage}
            dca_prompt = ai_advisor.generate_professional_prompt_dca(
                ticker, dca_params, dca_current, 
                best_dca_ret['lev'], best_dca_ret['return_pct'],
                base_dca_res=dca_base
            )
            st.code(dca_prompt, language="markdown")

    else:
        st.error("数据获取失败，请检查网络连接。")