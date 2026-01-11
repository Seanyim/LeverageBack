import streamlit as st

def apply_custom_css():
    st.markdown("""
    <style>
        .metric-card {background-color: #f8f9fa; padding: 15px; border-radius: 8px; border-left: 5px solid #3b82f6;}
        .dca-card {border-left: 5px solid #8b5cf6;}
        .math-container {margin-bottom: 20px;}
    </style>
    """, unsafe_allow_html=True)

def render_lump_math_box(metrics, title, rf=0.03):
    """一次性投入数学展示"""
    if not metrics: return
    with st.container(border=True):
        st.markdown(f"**🔢 {title} 核心算法**")
        st.caption("CAGR (年化收益)")
        st.latex(r"CAGR = (1 + R_{tot})^{\frac{252}{N}} - 1")
        st.markdown(f"结果: **{metrics['cagr']:.2%}**")
        st.divider()
        st.caption("Sharpe (夏普比率)")
        st.latex(r"Sharpe = \frac{CAGR - R_f}{\sigma}")
        st.markdown(f"结果: **{metrics['sharpe']:.2f}**")

def render_dca_math_box(metrics, title, rf=0.03):
    """
    [更新] 定投策略数学展示 (包含 Sharpe 公式)
    """
    if not metrics: return
    
    with st.container(border=True):
        st.markdown(f"**🔢 {title} 核心算法**")
        
        # 1. 终值积累
        st.caption("1. 终值积累 (Accumulation)")
        st.latex(r"V_{final} = \sum_{i=1}^{n} C \times \prod_{j=t_i}^{T} (1 + r_j)")
        st.markdown(f"预期终值: **${metrics['final_val']:,.0f}**")
        
        st.divider()
        
        # 2. 绝对收益率
        st.caption("2. 绝对收益率 (Total Return)")
        st.latex(r"R_{abs} = \frac{V_{final} - V_{cost}}{V_{cost}}")
        st.markdown(f"代入: $\\frac{{{metrics['final_val']:,.0f} - {metrics['total_inv']:,.0f}}}{{{metrics['total_inv']:,.0f}}}$")
        st.markdown(f"结果: **{metrics['abs_return']:.2%}**")

        st.divider()

        # 3. 夏普比率 (新增)
        st.caption("3. 夏普比率 (Sharpe Ratio)")
        st.latex(r"Sharpe = \frac{CAGR_{strat} - R_f}{\sigma_{strat}}")
        st.caption("注: 基于定投的底层策略表现计算")
        st.markdown(f"结果: **{metrics['sharpe']:.2f}**")