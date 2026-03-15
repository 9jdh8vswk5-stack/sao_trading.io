/* TradeX Pro Trading Bot Section
   Design: Dark code-heavy layout with visual MA crossover diagram
   Features: Full Python code display, strategy explanation, risk management
   Typography: JetBrains Mono for code, Syne for headings */

import { useRef, useEffect, useState } from "react";
import { Bot, TrendingUp, TrendingDown, AlertCircle, Copy, Check } from "lucide-react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Legend
} from "recharts";

// Simulated MA crossover data
const maData = (() => {
  const data: { day: number; price: number; ma50: number; ma200: number; signal: string }[] = [];
  let price = 100;
  let ma50 = 95;
  let ma200 = 98;
  for (let i = 0; i < 60; i++) {
    price += (Math.random() - 0.45) * 3;
    ma50 = ma50 * 0.98 + price * 0.02;
    ma200 = ma200 * 0.995 + price * 0.005;
    data.push({
      day: i + 1,
      price: parseFloat(price.toFixed(2)),
      ma50: parseFloat(ma50.toFixed(2)),
      ma200: parseFloat(ma200.toFixed(2)),
      signal: ma50 > ma200 ? "buy" : "sell",
    });
  }
  return data;
})();

const PYTHON_CODE_LINES = [
  '"""',
  'TradeX Pro — Golden Cross Trading Bot',
  'Strategy: 50-day MA crosses above 200-day MA (Golden Cross)',
  'Risk Management: 2% account risk per trade',
  'Libraries: pandas, backtrader',
  '"""',
  '',
  'import backtrader as bt',
  'import pandas as pd',
  'import yfinance as yf',
  '',
  '',
  'class GoldenCrossStrategy(bt.Strategy):',
  '    """',
  '    Golden Cross / Death Cross Strategy',
  '    - BUY  when MA50 crosses ABOVE MA200 (Golden Cross)',
  '    - SELL when MA50 crosses BELOW MA200 (Death Cross)',
  '    - Risk: 2% of account per trade (position sizing)',
  '    """',
  '',
  "    params = (",
  "        ('ma_fast', 50),    # Fast moving average period",
  "        ('ma_slow', 200),   # Slow moving average period",
  "        ('risk_pct', 0.02), # Risk 2% of account per trade",
  "    )",
  '',
  '    def __init__(self):',
  '        # Calculate moving averages',
  '        self.ma_fast = bt.indicators.SMA(',
  '            self.data.close,',
  '            period=self.params.ma_fast',
  '        )',
  '        self.ma_slow = bt.indicators.SMA(',
  '            self.data.close,',
  '            period=self.params.ma_slow',
  '        )',
  '',
  '        # Crossover signal: +1 = golden cross, -1 = death cross',
  '        self.crossover = bt.indicators.CrossOver(',
  '            self.ma_fast, self.ma_slow',
  '        )',
  '        self.order = None',
  '',
  '    def log(self, txt, dt=None):',
  '        dt = dt or self.datas[0].datetime.date(0)',
  "        print(f'[{dt}] {txt}')",
  '',
  '    def notify_order(self, order):',
  '        if order.status in [order.Completed]:',
  "            action = 'BUY' if order.isbuy() else 'SELL'",
  '            self.log(',
  "                f'{action} EXECUTED | '",
  "                f'Price: {order.executed.price:.2f} | '",
  "                f'Size: {order.executed.size:.4f}'",
  '            )',
  '        self.order = None',
  '',
  '    def next(self):',
  '        if self.order:',
  '            return',
  '',
  '        # ENTRY: Golden Cross detected',
  '        if self.crossover > 0 and not self.position:',
  '            account_value = self.broker.getvalue()',
  '            risk_amount   = account_value * self.params.risk_pct',
  '            stop_distance = self.data.close[0] * 0.02',
  '            size = risk_amount / stop_distance',
  '            self.log(',
  "                f'GOLDEN CROSS | MA50={self.ma_fast[0]:.2f} '",
  "                f'> MA200={self.ma_slow[0]:.2f} | Buying {size:.4f}'",
  '            )',
  '            self.order = self.buy(size=size)',
  '',
  '        # EXIT: Death Cross detected',
  '        elif self.crossover < 0 and self.position:',
  '            self.log(',
  "                f'DEATH CROSS | MA50={self.ma_fast[0]:.2f} '",
  "                f'< MA200={self.ma_slow[0]:.2f} | Closing position'",
  '            )',
  '            self.order = self.sell(size=self.position.size)',
  '',
  '',
  "def run_backtest(symbol='BTC-USD', start='2020-01-01',",
  "                 end='2024-01-01', initial_cash=5000.0):",
  '    """Run the Golden Cross backtest."""',
  '',
  '    df = yf.download(symbol, start=start, end=end)',
  '    data = bt.feeds.PandasData(dataname=df)',
  '',
  '    cerebro = bt.Cerebro()',
  '    cerebro.addstrategy(GoldenCrossStrategy)',
  '    cerebro.adddata(data)',
  '    cerebro.broker.setcash(initial_cash)',
  '    cerebro.broker.setcommission(commission=0.001)',
  '',
  '    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe")',
  '    cerebro.addanalyzer(bt.analyzers.DrawDown,    _name="drawdown")',
  '    cerebro.addanalyzer(bt.analyzers.Returns,     _name="returns")',
  '',
  "    print(f'Starting Portfolio: ${cerebro.broker.getvalue():,.2f}')",
  '    results = cerebro.run()',
  '    strat = results[0]',
  '',
  '    final_value = cerebro.broker.getvalue()',
  "    print(f'Final Portfolio:    ${final_value:,.2f}')",
  "    print(f'Total Return:       {((final_value/initial_cash)-1)*100:.2f}%')",
  "    sharpe = strat.analyzers.sharpe.get_analysis()['sharperatio']",
  "    print(f'Sharpe Ratio:       {sharpe:.3f}')",
  "    dd = strat.analyzers.drawdown.get_analysis()['max']['drawdown']",
  "    print(f'Max Drawdown:       {dd:.2f}%')",
  '',
  "    cerebro.plot(style='candlestick')",
  '    return results',
  '',
  '',
  "if __name__ == '__main__':",
  '    run_backtest(',
  "        symbol='BTC-USD',",
  "        start='2020-01-01',",
  "        end='2024-01-01',",
  '        initial_cash=5000.0,',
  '    )',
];

const strategyPoints = [
  {
    icon: TrendingUp,
    color: "oklch(0.75 0.2 145)",
    colorHex: "#00e676",
    title: "Golden Cross — Buy Signal",
    desc: "When the 50-day MA crosses above the 200-day MA, momentum is shifting bullish. This is one of the most reliable long-term trend signals.",
  },
  {
    icon: TrendingDown,
    color: "oklch(0.65 0.22 25)",
    colorHex: "#ff5252",
    title: "Death Cross — Sell Signal",
    desc: "When the 50-day MA crosses below the 200-day MA, the trend is turning bearish. Exit the position to protect capital.",
  },
  {
    icon: AlertCircle,
    color: "oklch(0.78 0.15 85)",
    colorHex: "#ffd700",
    title: "2% Risk Rule",
    desc: "Never risk more than 2% of your account on a single trade. Position size = (Account × 2%) ÷ Stop Distance.",
  },
];

function highlightLine(line: string): string {
  // Comment lines
  if (line.trim().startsWith('#') || line.trim().startsWith('"""') || line.trim() === '"""') {
    return `<span style="color:oklch(0.55 0.01 250)">${line}</span>`;
  }
  // Keywords
  const keywords = ['import', 'from', 'class', 'def', 'return', 'if', 'elif', 'else', 'for', 'in', 'not', 'and', 'or', 'True', 'False', 'None', 'self', 'print'];
  let result = line;
  keywords.forEach(kw => {
    result = result.replace(new RegExp(`\\b(${kw})\\b`, 'g'), `<span style="color:oklch(0.65 0.15 270)">$1</span>`);
  });
  // Strings
  result = result.replace(/('[^']*'|"[^"]*")/g, `<span style="color:oklch(0.78 0.15 85)">$1</span>`);
  // Numbers
  result = result.replace(/\b(\d+\.?\d*)\b/g, `<span style="color:oklch(0.75 0.2 145)">$1</span>`);
  return result;
}

export default function TradingBotSection() {
  const [copied, setCopied] = useState(false);
  const [visible, setVisible] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) setVisible(true); },
      { threshold: 0.05 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  const handleCopy = () => {
    navigator.clipboard.writeText(PYTHON_CODE_LINES.join('\n'));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const crossoverPoints = maData.filter((d, i) =>
    i > 0 && (
      (maData[i - 1].ma50 < maData[i - 1].ma200 && d.ma50 > d.ma200) ||
      (maData[i - 1].ma50 > maData[i - 1].ma200 && d.ma50 < d.ma200)
    )
  );

  return (
    <section id="bot" className="py-24 relative" ref={ref}>
      <div className="container">
        {/* Section header */}
        <div className={`text-center mb-16 transition-all duration-700 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[oklch(0.75_0.2_145/10%)] border border-[oklch(0.75_0.2_145/25%)] mb-4">
            <Bot className="w-3.5 h-3.5 text-[oklch(0.75_0.2_145)]" />
            <span className="text-[oklch(0.75_0.2_145)] text-xs font-semibold tracking-wider uppercase font-['DM_Sans']">
              Algorithmic Trading
            </span>
          </div>
          <h2 className="font-['Syne'] font-extrabold text-4xl lg:text-5xl text-white mb-4">
            Python{" "}
            <span className="gradient-text-green">Trading Bot</span>
          </h2>
          <p className="text-[oklch(0.6_0.01_250)] text-lg max-w-2xl mx-auto font-['DM_Sans']">
            A production-ready Golden Cross strategy using Backtrader — with position sizing,
            risk management, and full backtesting capabilities.
          </p>
        </div>

        <div className={`grid lg:grid-cols-2 gap-8 mb-8 transition-all duration-700 delay-200 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          {/* Strategy points */}
          <div className="space-y-4">
            <h3 className="font-['Syne'] font-bold text-white text-xl mb-5">Strategy Logic</h3>
            {strategyPoints.map((p) => {
              const Icon = p.icon;
              return (
                <div key={p.title} className="glass-card p-5 flex gap-4">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0"
                    style={{ background: p.colorHex + "20" }}
                  >
                    <Icon className="w-5 h-5" style={{ color: p.colorHex }} />
                  </div>
                  <div>
                    <div className="font-['Syne'] font-bold text-white text-sm mb-1">{p.title}</div>
                    <div className="text-[oklch(0.6_0.01_250)] text-sm font-['DM_Sans'] leading-relaxed">{p.desc}</div>
                  </div>
                </div>
              );
            })}

            {/* Bot visual */}
            <div className="glass-card overflow-hidden rounded-xl">
              <img
                src="https://d2xsxph8kpxj0f.cloudfront.net/310519663440931645/KxVyxevaWzqXpopedjvNdA/trading-bot-visual-d9XgduSLTHF2sFPfEgiUYp.webp"
                alt="Golden Cross Trading Bot Visualization"
                className="w-full h-48 object-cover"
              />
            </div>
          </div>

          {/* MA Crossover Chart */}
          <div className="glass-card p-6">
            <h3 className="font-['Syne'] font-bold text-white text-sm mb-1">Golden Cross Simulation</h3>
            <p className="text-[oklch(0.5_0.01_250)] text-xs font-['DM_Sans'] mb-4">
              Simulated 60-day price action with MA crossover signals
            </p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={maData} margin={{ top: 5, right: 5, bottom: 0, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis
                    dataKey="day"
                    tick={{ fill: "rgba(180,180,200,0.5)", fontSize: 10, fontFamily: "DM Sans" }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    tick={{ fill: "rgba(180,180,200,0.5)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                    tickLine={false}
                    axisLine={false}
                    width={35}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "oklch(0.13 0.02 250)",
                      border: "1px solid rgba(255,255,255,0.1)",
                      borderRadius: "0.5rem",
                      fontFamily: "JetBrains Mono",
                      fontSize: "11px",
                      color: "white",
                    }}
                  />
                  <Legend
                    wrapperStyle={{ fontSize: "11px", fontFamily: "DM Sans", color: "rgba(180,180,200,0.7)" }}
                  />
                  <Line type="monotone" dataKey="price" stroke="rgba(180,180,200,0.4)" strokeWidth={1} dot={false} name="Price" />
                  <Line type="monotone" dataKey="ma50" stroke="#00e676" strokeWidth={2} dot={false} name="MA 50" />
                  <Line type="monotone" dataKey="ma200" stroke="#ffd700" strokeWidth={2} dot={false} name="MA 200" />
                  {crossoverPoints.map((p, i) => (
                    <ReferenceLine
                      key={i}
                      x={p.day}
                      stroke={p.ma50 > p.ma200 ? "#00e676" : "#ff5252"}
                      strokeDasharray="4 2"
                      strokeWidth={1.5}
                      label={{
                        value: p.ma50 > p.ma200 ? "BUY" : "SELL",
                        fill: p.ma50 > p.ma200 ? "#00e676" : "#ff5252",
                        fontSize: 9,
                        fontFamily: "JetBrains Mono",
                      }}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Risk calc */}
            <div className="mt-4 p-3 rounded-lg" style={{ background: "rgba(255,215,0,0.05)", border: "1px solid rgba(255,215,0,0.15)" }}>
              <div className="text-xs font-bold font-['DM_Sans'] mb-2" style={{ color: "#ffd700" }}>
                2% Risk Rule Calculator — $5,000 Account
              </div>
              <div className="grid grid-cols-3 gap-2 text-xs font-['JetBrains_Mono']">
                <div>
                  <div className="text-white/40">Account</div>
                  <div className="text-white font-semibold">$5,000</div>
                </div>
                <div>
                  <div className="text-white/40">Max Risk</div>
                  <div className="font-semibold" style={{ color: "#ffd700" }}>$100</div>
                </div>
                <div>
                  <div className="text-white/40">Max Loss</div>
                  <div className="font-semibold" style={{ color: "#ff5252" }}>-$100</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Full Python code */}
        <div className={`transition-all duration-700 delay-400 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="code-block">
            <div className="flex items-center justify-between px-5 py-3 border-b border-white/5">
              <div className="flex items-center gap-3">
                <div className="flex gap-1.5">
                  <div className="w-3 h-3 rounded-full" style={{ background: "#ff5252" }} />
                  <div className="w-3 h-3 rounded-full" style={{ background: "#ffd700" }} />
                  <div className="w-3 h-3 rounded-full" style={{ background: "#00e676" }} />
                </div>
                <span className="text-white/40 text-xs font-['DM_Sans']">golden_cross_bot.py</span>
              </div>
              <button
                onClick={handleCopy}
                className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-white/5 hover:bg-white/10 transition-colors text-xs text-white/50 hover:text-white font-['DM_Sans']"
              >
                {copied
                  ? <><Check className="w-3.5 h-3.5" style={{ color: "#00e676" }} /> Copied!</>
                  : <><Copy className="w-3.5 h-3.5" /> Copy</>
                }
              </button>
            </div>
            <div className="p-5 overflow-x-auto max-h-96 overflow-y-auto">
              <pre className="text-xs leading-relaxed font-['JetBrains_Mono']">
                {PYTHON_CODE_LINES.map((line, i) => (
                  <span key={i} className="block">
                    <span className="text-white/20 select-none mr-4 inline-block w-6 text-right" style={{ fontSize: "10px" }}>
                      {i + 1}
                    </span>
                    <span dangerouslySetInnerHTML={{ __html: highlightLine(line) }} />
                  </span>
                ))}
              </pre>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
