/* TradeX Pro Dashboard Section
   Design: Dark luxury — interactive candlestick chart, balance card, buy/sell UI
   Uses custom SVG CandlestickChart for precise visual rendering
   Typography: Syne for headings, JetBrains Mono for numbers */

import { useState, useRef, useEffect } from "react";
import {
  TrendingUp, TrendingDown, Home, BarChart2, FileText,
  Bell, Lock, RefreshCw, Wifi
} from "lucide-react";
import CandlestickChart from "./CandlestickChart";

const candles = [
  { time: "Mar 1",  open: 78200, close: 79850, high: 80400, low: 77600, vol: 2.1 },
  { time: "Mar 2",  open: 79850, close: 78900, high: 80200, low: 78300, vol: 1.8 },
  { time: "Mar 3",  open: 78900, close: 80500, high: 81200, low: 78700, vol: 2.4 },
  { time: "Mar 4",  open: 80500, close: 81800, high: 82500, low: 80100, vol: 2.9 },
  { time: "Mar 5",  open: 81800, close: 80200, high: 82100, low: 79800, vol: 2.2 },
  { time: "Mar 6",  open: 80200, close: 82400, high: 83000, low: 79900, vol: 3.1 },
  { time: "Mar 7",  open: 82400, close: 83900, high: 84600, low: 82000, vol: 2.7 },
  { time: "Mar 8",  open: 83900, close: 82700, high: 84200, low: 82400, vol: 1.9 },
  { time: "Mar 9",  open: 82700, close: 84100, high: 84800, low: 82300, vol: 2.5 },
  { time: "Mar 10", open: 84100, close: 85200, high: 85800, low: 83700, vol: 3.3 },
  { time: "Mar 11", open: 85200, close: 83800, high: 85600, low: 83400, vol: 2.1 },
  { time: "Mar 12", open: 83800, close: 84900, high: 85300, low: 83500, vol: 2.6 },
  { time: "Mar 13", open: 84900, close: 86100, high: 86700, low: 84600, vol: 3.0 },
  { time: "Mar 14", open: 86100, close: 84700, high: 86400, low: 84300, vol: 2.3 },
  { time: "Mar 15", open: 84700, close: 84231, high: 85100, low: 84000, vol: 1.7 },
];

const timeframes = ["1H", "4H", "1D", "1W", "1M"];

const portfolioItems = [
  { symbol: "BTC", name: "Bitcoin",  amount: "0.4821", value: "$40,621", change: "+2.15%", up: true },
  { symbol: "ETH", name: "Ethereum", amount: "8.234",  value: "$31,670", change: "+1.82%", up: true },
  { symbol: "SOL", name: "Solana",   amount: "65.4",   value: "$11,940", change: "-0.94%", up: false },
];

export default function DashboardSection() {
  const [activeTimeframe, setActiveTimeframe] = useState("1D");
  const [orderType, setOrderType] = useState<"buy" | "sell">("buy");
  const [amount, setAmount] = useState("0.05");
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

  const totalBalance = 84231.50;
  const dayChange = +2.15;

  return (
    <section id="dashboard" className="py-24 relative" ref={ref}>
      <div className="container">
        {/* Section header */}
        <div className={`text-center mb-16 transition-all duration-700 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[oklch(0.75_0.2_145/10%)] border border-[oklch(0.75_0.2_145/25%)] mb-4">
            <BarChart2 className="w-3.5 h-3.5 text-[oklch(0.75_0.2_145)]" />
            <span className="text-[oklch(0.75_0.2_145)] text-xs font-semibold tracking-wider uppercase font-['DM_Sans']">
              UI/UX Design Showcase
            </span>
          </div>
          <h2 className="font-['Syne'] font-extrabold text-4xl lg:text-5xl text-white mb-4">
            High-Fidelity{" "}
            <span className="gradient-text-green">Trading Dashboard</span>
          </h2>
          <p className="text-[oklch(0.6_0.01_250)] text-lg max-w-2xl mx-auto font-['DM_Sans']">
            A professional dark-mode Bitcoin dashboard with real-time candlestick charts,
            portfolio tracking, and seamless buy/sell execution — built for serious traders.
          </p>
        </div>

        <div className={`grid lg:grid-cols-3 gap-6 transition-all duration-700 delay-200 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          {/* Main chart area */}
          <div className="lg:col-span-2 space-y-4">
            {/* Balance card */}
            <div className="glass-card p-6 relative overflow-hidden">
              <div className="absolute top-0 right-0 w-48 h-48 bg-[oklch(0.75_0.2_145/8%)] rounded-full blur-3xl -translate-y-1/2 translate-x-1/4" />
              <div className="relative">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[oklch(0.55_0.01_250)] text-sm font-['DM_Sans']">Total Balance</span>
                  <div className="flex items-center gap-1.5 text-xs text-[oklch(0.55_0.01_250)] font-['DM_Sans']">
                    <span className="w-1.5 h-1.5 rounded-full bg-[oklch(0.75_0.2_145)] live-dot" />
                    Live
                  </div>
                </div>
                <div className="font-['Syne'] font-extrabold text-4xl text-white mb-1">
                  ${totalBalance.toLocaleString("en-US", { minimumFractionDigits: 2 })}
                </div>
                <div className="flex items-center gap-2">
                  <span className={`flex items-center gap-1 text-sm font-semibold font-['DM_Sans'] ${dayChange > 0 ? "text-[oklch(0.75_0.2_145)]" : "text-[oklch(0.65_0.22_25)]"}`}>
                    {dayChange > 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                    {dayChange > 0 ? "+" : ""}{dayChange}% today
                  </span>
                  <span className="text-[oklch(0.45_0.01_250)] text-sm font-['JetBrains_Mono']">
                    +$1,768.40
                  </span>
                </div>
              </div>
            </div>

            {/* Chart card */}
            <div className="glass-card p-6">
              {/* Chart header */}
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-[oklch(0.75_0.2_145/20%)] flex items-center justify-center">
                    <span className="text-[oklch(0.75_0.2_145)] text-xs font-bold font-['JetBrains_Mono']">₿</span>
                  </div>
                  <div>
                    <div className="font-['Syne'] font-bold text-white text-sm">BTC / USD</div>
                    <div className="font-['JetBrains_Mono'] text-xs text-[oklch(0.55_0.01_250)]">Bitcoin</div>
                  </div>
                  <div className="ml-2">
                    <div className="font-['JetBrains_Mono'] font-bold text-white text-lg">$84,231.50</div>
                    <div className="text-[oklch(0.75_0.2_145)] text-xs font-['DM_Sans']">+2.15% (24h)</div>
                  </div>
                </div>
                <div className="flex items-center gap-1 bg-white/5 rounded-lg p-1">
                  {timeframes.map((tf) => (
                    <button
                      key={tf}
                      onClick={() => setActiveTimeframe(tf)}
                      className={`px-3 py-1 text-xs rounded-md font-['DM_Sans'] transition-all ${
                        activeTimeframe === tf
                          ? "bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] font-semibold"
                          : "text-white/50 hover:text-white"
                      }`}
                    >
                      {tf}
                    </button>
                  ))}
                </div>
              </div>

              {/* Custom SVG Candlestick Chart */}
              <CandlestickChart data={candles} height={220} />

              {/* Volume bars */}
              <div className="mt-2 flex items-end gap-0.5 h-10">
                {candles.map((c, i) => (
                  <div
                    key={i}
                    className="flex-1 rounded-t-sm transition-all"
                    style={{
                      height: `${(c.vol / 3.5) * 100}%`,
                      background: c.close >= c.open ? "rgba(0,230,118,0.35)" : "rgba(255,82,82,0.35)",
                    }}
                  />
                ))}
              </div>
              <div className="text-[oklch(0.45_0.01_250)] text-xs font-['DM_Sans'] mt-1">Volume (Billions)</div>

              {/* Chart legend */}
              <div className="flex items-center gap-4 mt-3 pt-3 border-t border-white/5">
                <div className="flex items-center gap-1.5">
                  <div className="w-3 h-0.5 bg-[#ffd700] opacity-70" style={{ borderTop: "2px dashed #ffd700" }} />
                  <span className="text-xs text-white/40 font-['DM_Sans']">MA (5)</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-3 h-3 rounded-sm bg-[#00e676] opacity-80" />
                  <span className="text-xs text-white/40 font-['DM_Sans']">Bullish</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-3 h-3 rounded-sm border border-[#ff5252] opacity-80" />
                  <span className="text-xs text-white/40 font-['DM_Sans']">Bearish</span>
                </div>
              </div>
            </div>

            {/* Portfolio */}
            <div className="glass-card p-6">
              <h3 className="font-['Syne'] font-bold text-white mb-4">Portfolio Holdings</h3>
              <div className="space-y-3">
                {portfolioItems.map((item) => (
                  <div key={item.symbol} className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-white/8 flex items-center justify-center">
                        <span className="text-xs font-bold text-white font-['JetBrains_Mono']">{item.symbol[0]}</span>
                      </div>
                      <div>
                        <div className="text-sm font-semibold text-white font-['DM_Sans']">{item.name}</div>
                        <div className="text-xs text-[oklch(0.5_0.01_250)] font-['JetBrains_Mono']">{item.amount} {item.symbol}</div>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-semibold text-white font-['JetBrains_Mono']">{item.value}</div>
                      <div className={`text-xs font-['DM_Sans'] ${item.up ? "text-[oklch(0.75_0.2_145)]" : "text-[oklch(0.65_0.22_25)]"}`}>
                        {item.change}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Right panel — Order form + Mobile mockup */}
          <div className="space-y-4">
            {/* Order form */}
            <div className="glass-card p-6">
              <h3 className="font-['Syne'] font-bold text-white mb-4">Place Order</h3>

              {/* Buy/Sell toggle */}
              <div className="flex rounded-xl overflow-hidden mb-5 bg-white/5 p-1">
                <button
                  onClick={() => setOrderType("buy")}
                  className={`flex-1 py-2.5 text-sm font-semibold rounded-lg transition-all font-['DM_Sans'] ${
                    orderType === "buy"
                      ? "bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] glow-green"
                      : "text-white/50 hover:text-white"
                  }`}
                >
                  Buy
                </button>
                <button
                  onClick={() => setOrderType("sell")}
                  className={`flex-1 py-2.5 text-sm font-semibold rounded-lg transition-all font-['DM_Sans'] ${
                    orderType === "sell"
                      ? "bg-[oklch(0.65_0.22_25)] text-white glow-red"
                      : "text-white/50 hover:text-white"
                  }`}
                >
                  Sell
                </button>
              </div>

              {/* Market price */}
              <div className="mb-4 p-3 rounded-lg bg-white/5 border border-white/8">
                <div className="flex justify-between items-center">
                  <span className="text-xs text-[oklch(0.5_0.01_250)] font-['DM_Sans']">Market Price</span>
                  <span className="text-xs text-[oklch(0.5_0.01_250)] font-['DM_Sans']">BTC/USD</span>
                </div>
                <div className="font-['JetBrains_Mono'] font-bold text-white text-lg mt-1">$84,231.50</div>
              </div>

              {/* Amount input */}
              <div className="mb-4">
                <label className="text-xs text-[oklch(0.5_0.01_250)] font-['DM_Sans'] mb-1.5 block">Amount (BTC)</label>
                <div className="flex items-center gap-2 p-3 rounded-lg bg-white/5 border border-white/10 focus-within:border-[oklch(0.75_0.2_145/50%)] transition-colors">
                  <input
                    type="number"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    className="flex-1 bg-transparent text-white font-['JetBrains_Mono'] text-sm outline-none"
                    step="0.001"
                    min="0"
                  />
                  <span className="text-[oklch(0.5_0.01_250)] text-xs font-['DM_Sans']">BTC</span>
                </div>
              </div>

              {/* Total */}
              <div className="mb-5 flex justify-between items-center p-3 rounded-lg bg-white/3 border border-white/5">
                <span className="text-xs text-[oklch(0.5_0.01_250)] font-['DM_Sans']">Total</span>
                <span className="font-['JetBrains_Mono'] font-semibold text-white text-sm">
                  ${(parseFloat(amount || "0") * 84231.5).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </span>
              </div>

              {/* Action button */}
              <button
                className={`w-full py-3.5 rounded-xl font-semibold text-sm font-['DM_Sans'] transition-all ${
                  orderType === "buy"
                    ? "bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] glow-green hover:bg-[oklch(0.82_0.18_145)]"
                    : "bg-[oklch(0.65_0.22_25)] text-white glow-red hover:bg-[oklch(0.72_0.2_25)]"
                }`}
              >
                {orderType === "buy" ? "Buy Bitcoin" : "Sell Bitcoin"}
              </button>

              <div className="mt-3 text-center text-xs text-[oklch(0.4_0.01_250)] font-['DM_Sans']">
                Available: 0.4821 BTC · $40,621.00
              </div>
            </div>

            {/* Mobile app UI preview */}
            <div className="glass-card p-5">
              <h3 className="font-['Syne'] font-bold text-white text-sm mb-3">Mobile App Preview</h3>

              {/* Phone frame */}
              <div className="relative mx-auto w-48 bg-[oklch(0.07_0.015_250)] rounded-[2rem] border-2 border-white/10 overflow-hidden shadow-2xl">
                {/* Status bar */}
                <div className="flex justify-between items-center px-4 py-2 bg-[oklch(0.07_0.015_250)]">
                  <span className="text-white text-[10px] font-['JetBrains_Mono']">9:41</span>
                  <div className="flex items-center gap-1">
                    <Wifi className="w-3 h-3 text-white/70" />
                    <div className="flex gap-0.5 items-end">
                      {[2, 3, 4, 4].map((h, i) => (
                        <div key={i} className="w-0.5 bg-white/70 rounded-sm" style={{ height: `${h * 2}px` }} />
                      ))}
                    </div>
                  </div>
                </div>

                {/* App content */}
                <div className="px-3 pb-3 space-y-2">
                  {/* Balance */}
                  <div className="text-center py-2">
                    <div className="text-white/50 text-[9px] font-['DM_Sans']">Total Balance</div>
                    <div className="text-white font-['Syne'] font-bold text-lg">$84,231.50</div>
                    <div className="text-[oklch(0.75_0.2_145)] text-[9px] font-['DM_Sans']">+2.15% today</div>
                  </div>

                  {/* Mini chart */}
                  <div className="h-20 bg-[oklch(0.1_0.015_250)] rounded-lg flex items-end gap-0.5 p-2 overflow-hidden">
                    {candles.slice(-10).map((c, i) => (
                      <div
                        key={i}
                        className="flex-1 rounded-sm"
                        style={{
                          height: `${Math.max(((c.close - 82000) / 4000) * 60 + 10, 5)}%`,
                          background: c.close >= c.open ? "#00e676" : "#ff5252",
                          opacity: 0.8,
                        }}
                      />
                    ))}
                  </div>

                  {/* Buy/Sell buttons */}
                  <div className="flex gap-2">
                    <button className="flex-1 py-2 rounded-lg bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] text-[10px] font-bold font-['DM_Sans']">
                      Buy
                    </button>
                    <button className="flex-1 py-2 rounded-lg bg-[oklch(0.65_0.22_25)] text-white text-[10px] font-bold font-['DM_Sans']">
                      Sell
                    </button>
                  </div>
                </div>

                {/* Nav bar */}
                <div className="flex justify-around items-center px-2 py-2 bg-[oklch(0.1_0.015_250)] border-t border-white/5">
                  {[Home, BarChart2, RefreshCw, Bell, Lock].map((Icon, i) => (
                    <div key={i} className={`p-1.5 rounded-lg ${i === 1 ? "bg-[oklch(0.75_0.2_145/20%)]" : ""}`}>
                      <Icon className={`w-3.5 h-3.5 ${i === 1 ? "text-[oklch(0.75_0.2_145)]" : "text-white/30"}`} />
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Market stats */}
            <div className="glass-card p-5 grid grid-cols-2 gap-3">
              {[
                { label: "Market Cap", value: "$1.65T", sub: "BTC dominance" },
                { label: "24h High", value: "$85,100", sub: "Today's peak" },
                { label: "24h Low", value: "$83,400", sub: "Today's floor" },
                { label: "Fear & Greed", value: "72 — Greed", sub: "Market sentiment" },
              ].map((s) => (
                <div key={s.label} className="p-3 rounded-lg bg-white/3 border border-white/5">
                  <div className="text-[oklch(0.5_0.01_250)] text-xs font-['DM_Sans']">{s.label}</div>
                  <div className="text-white text-sm font-semibold font-['JetBrains_Mono'] mt-1">{s.value}</div>
                  <div className="text-[oklch(0.4_0.01_250)] text-[10px] font-['DM_Sans']">{s.sub}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
