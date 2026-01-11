def generate_professional_prompt_lump(ticker, params, current_m, best_sharpe_m, best_cagr_m):
    """生成一次性投入的专业级提示词"""
    return f"""
# Role: 华尔街资深量化风险官 (Senior Quant Risk Manager)

# Context:
我正在评估一个针对 {ticker} 的杠杆 ETF 策略（Buy & Hold）。该策略旨在平衡波动率损耗 (Volatility Drag) 与杠杆复利效应。
请基于以下数学回测数据，输出一份专业的风险评估报告。

# 1. 回测边界条件 (Parameters)
- 标的资产: {ticker}
- 回测周期: {params['period']}
- 目标杠杆: {params['leverage']}x (每日再平衡 Daily Rebalancing)
- 融资成本 (Cost of Debt): {params['cost_rate']:.2%}
- 无风险利率 (Rf): {params['rf']:.2%}

# 2. 策略表现 (Performance Metrics)
- [当前设置 {params['leverage']}x]:
  - CAGR (几何年化): {current_m['cagr']:.2%}
  - Sharpe Ratio: {current_m['sharpe']:.2f}
  - Max Drawdown: {current_m['mdd']:.2%}
  - Annualized Volatility: {current_m['volatility']:.2%}

- [数学最优解 (Efficient Frontier)]:
  - 最佳夏普点 (Sweet Spot): {best_sharpe_m['lev']:.1f}x (Sharpe: {best_sharpe_m['sharpe']:.2f})
  - 最大收益点 (Max Return): {best_cagr_m['lev']:.1f}x (CAGR: {best_cagr_m['cagr']:.2%}, Vol: {best_cagr_m['volatility']:.2%})

# 3. 分析要求 (Analysis Requirements)
请从数学期望和尾部风险角度进行分析：
1. **波动率损耗分析**: 基于当前波动率 {current_m['volatility']:.2%}，根据近似公式 $Drag \\approx 0.5 \\times L \\times (L-1) \\times \\sigma^2$，估算当前的理论损耗水平。
2. **夏普比率评估**: 为何当前杠杆 ({params['leverage']}x) 的夏普比率低于/高于最优值？是否存在"收益不抵风险"的情况？
3. **破产风险 (Ruin Risk)**: 结合最大回撤 {current_m['mdd']:.2%}，评估在极瑞行情下的生存概率。
4. **操作建议**: 针对机构投资者，给出关于 Kelly Criterion (凯利公式) 的仓位管理建议。

请使用金融专业术语，逻辑严密，直接给出结论。
"""

def generate_professional_prompt_dca(ticker, params, dca_res, best_lev, best_ret, base_dca_res=None):
    """生成定投策略的专业级提示词 (修复版)"""
    
    # 准备基准数据字符串
    base_info = "N/A"
    if base_dca_res:
        base_info = f"{base_dca_res['abs_return']:.2%}"

    return f"""
# Role: 资深资产配置专家 (Asset Allocation Specialist)

# Context:
正在分析 {ticker} 的定期定额 (DCA) 杠杆投资策略。目标是利用 DCA 的"平均成本法"特性来对抗杠杆 ETF 的波动率损耗。

# 1. 策略配置
- 投资方式: {params['freq']} 定投
- 单次投入: ${params['amount']}
- 目标杠杆: {params['leverage']}x

# 2. 现金流分析 (Cash Flow Analysis)
- 累计本金 (Principal): ${dca_res['total_inv']:,.0f}
- 策略终值 (Terminal Value): ${dca_res['final_val']:,.0f}
- 绝对收益率 (Abs Return): {dca_res['abs_return']:.2%} (vs 基准 1x: {base_info})

# 3. 敏感性扫描结果
- 该时间段内，定投模式下的**全局最优杠杆**为: {best_lev:.1f}x
- 对应最高收益率: {best_ret:.2%}

# 4. 分析要求
1. **DCA 平滑效应**: 请从数学角度解释，为何定投模式下的最佳杠杆 ({best_lev:.1f}x) 通常高于一次性投入的最佳杠杆？
2. **择时风险 (Timing Risk)**: 分析定投策略在"先跌后涨"与"先涨后跌"两种路径下的表现差异。
3. **执行建议**: 对于长期养老金账户，配置此类高波动杠杆资产的建议比例是多少？

输出风格：专业、客观、数据驱动。
"""