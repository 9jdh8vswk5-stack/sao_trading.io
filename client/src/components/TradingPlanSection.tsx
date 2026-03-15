/* TradeX Pro Trading Plan Section
   Design: Dark luxury with checklist UI, RSI gauge, journal template
   Features: Daily checklist, entry/exit rules, emotion tracking
   Typography: Syne for headings, DM Sans for body */

import { useRef, useEffect, useState } from "react";
import {
  BookOpen, CheckSquare, TrendingUp, Brain,
  Clock, Target, AlertTriangle, BarChart2,
  ChevronDown, ChevronUp, Star
} from "lucide-react";
import {
  RadialBarChart, RadialBar, ResponsiveContainer, PolarAngleAxis
} from "recharts";

const entryRules = [
  {
    id: 1,
    rule: "RSI is between 40–60 (neutral zone) or bouncing from oversold (<30)",
    indicator: "RSI",
    priority: "critical",
  },
  {
    id: 2,
    rule: "Volume is at least 1.5× the 20-day average volume on the signal candle",
    indicator: "Volume",
    priority: "critical",
  },
  {
    id: 3,
    rule: "Price is above the 50-day and 200-day moving averages (uptrend confirmed)",
    indicator: "MA",
    priority: "high",
  },
  {
    id: 4,
    rule: "Risk/Reward ratio is at least 1:2 (risk $1 to make $2)",
    indicator: "R:R",
    priority: "high",
  },
  {
    id: 5,
    rule: "No major economic news release within 30 minutes of entry",
    indicator: "News",
    priority: "medium",
  },
];

const exitRules = [
  {
    id: 1,
    rule: "RSI reaches overbought territory (>70) — start scaling out 50% of position",
    indicator: "RSI",
    priority: "critical",
  },
  {
    id: 2,
    rule: "Volume drops sharply (< 0.5× average) on continuation candles — momentum fading",
    indicator: "Volume",
    priority: "high",
  },
  {
    id: 3,
    rule: "Price hits the pre-defined take profit target (2× the initial risk)",
    indicator: "Target",
    priority: "critical",
  },
  {
    id: 4,
    rule: "Stop loss is hit — exit immediately, no averaging down",
    indicator: "Stop",
    priority: "critical",
  },
  {
    id: 5,
    rule: "End of trading session — close all intraday positions before market close",
    indicator: "Time",
    priority: "medium",
  },
];

const dailyChecklist = [
  { time: "Pre-Market (8:00 AM)", items: [
    "Review overnight news and economic calendar",
    "Check BTC/ETH price action and key levels",
    "Identify 2–3 high-probability setups for the day",
    "Set daily loss limit: max -$150 (3% of $5,000)",
  ]},
  { time: "Market Open (9:30 AM)", items: [
    "Wait 15 minutes — do not trade the first 15 min",
    "Confirm volume is above average on your watchlist",
    "Check RSI on 1H and 4H timeframes for confluence",
    "Enter only if all entry rules are met — no FOMO",
  ]},
  { time: "Mid-Session (12:00 PM)", items: [
    "Review open positions and adjust stop losses",
    "Check if daily loss limit is approaching — stop if so",
    "Log any trades taken with entry/exit rationale",
    "Assess emotional state — take a break if needed",
  ]},
  { time: "Post-Market (4:00 PM)", items: [
    "Record all trades in the journal with screenshots",
    "Calculate daily P&L and compare to expectations",
    "Rate your emotional discipline (1–10 scale)",
    "Identify one lesson learned from today's session",
  ]},
];

const emotionScales = [
  { emotion: "Confidence", value: 7, color: "#00e676", desc: "Healthy confidence — trust your system" },
  { emotion: "Fear", value: 3, color: "#ffd700", desc: "Low fear — good for disciplined execution" },
  { emotion: "Greed", value: 2, color: "#ff5252", desc: "Minimal greed — avoid overtrading" },
  { emotion: "FOMO", value: 4, color: "#ff8c00", desc: "Moderate — watch for impulsive entries" },
];

const journalTemplate = [
  { label: "Date & Session", placeholder: "Mar 16, 2026 — Morning Session" },
  { label: "Market Bias", placeholder: "Bullish — BTC holding above $84k support" },
  { label: "Trades Taken", placeholder: "2 trades: BTC long @ $83,800, closed @ $84,600" },
  { label: "P&L", placeholder: "+$160 (3.2% gain on risk)" },
  { label: "Emotion Score", placeholder: "8/10 — Stayed disciplined, no FOMO trades" },
  { label: "Lesson Learned", placeholder: "Waited for RSI confirmation — paid off" },
];

const priorityColors: Record<string, string> = {
  critical: "#ff5252",
  high: "#ffd700",
  medium: "#00e676",
};

export default function TradingPlanSection() {
  const [activeTab, setActiveTab] = useState<"entry" | "exit">("entry");
  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({});
  const [expandedSession, setExpandedSession] = useState<number | null>(0);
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

  const toggleCheck = (key: string) => {
    setCheckedItems(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const rules = activeTab === "entry" ? entryRules : exitRules;

  return (
    <section id="plan" className="py-24 relative" ref={ref}>
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-[oklch(0.11_0.02_250/40%)] to-transparent pointer-events-none" />

      <div className="container relative">
        {/* Section header */}
        <div className={`text-center mb-16 transition-all duration-700 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full mb-4" style={{ background: "rgba(255,215,0,0.08)", border: "1px solid rgba(255,215,0,0.2)" }}>
            <BookOpen className="w-3.5 h-3.5" style={{ color: "#ffd700" }} />
            <span className="text-xs font-semibold tracking-wider uppercase font-['DM_Sans']" style={{ color: "#ffd700" }}>
              Trading Psychology
            </span>
          </div>
          <h2 className="font-['Syne'] font-extrabold text-4xl lg:text-5xl text-white mb-4">
            Daily{" "}
            <span className="gradient-text-gold">Trading Plan</span>
          </h2>
          <p className="text-[oklch(0.6_0.01_250)] text-lg max-w-2xl mx-auto font-['DM_Sans']">
            A veteran trader's framework for a $5,000 account — entry/exit rules based on RSI
            and Volume, plus an emotional journal to prevent overtrading.
          </p>
        </div>

        <div className={`grid lg:grid-cols-3 gap-6 transition-all duration-700 delay-200 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          {/* Left — Entry/Exit rules */}
          <div className="lg:col-span-2 space-y-5">
            {/* Rules tabs */}
            <div className="glass-card p-6">
              <div className="flex items-center justify-between mb-5">
                <h3 className="font-['Syne'] font-bold text-white text-xl">Trading Rules</h3>
                <div className="flex rounded-lg overflow-hidden bg-white/5 p-1">
                  <button
                    onClick={() => setActiveTab("entry")}
                    className={`px-4 py-1.5 text-sm rounded-md font-['DM_Sans'] transition-all ${
                      activeTab === "entry"
                        ? "bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] font-semibold"
                        : "text-white/50 hover:text-white"
                    }`}
                  >
                    Entry Rules
                  </button>
                  <button
                    onClick={() => setActiveTab("exit")}
                    className={`px-4 py-1.5 text-sm rounded-md font-['DM_Sans'] transition-all ${
                      activeTab === "exit"
                        ? "bg-[oklch(0.65_0.22_25)] text-white font-semibold"
                        : "text-white/50 hover:text-white"
                    }`}
                  >
                    Exit Rules
                  </button>
                </div>
              </div>

              <div className="space-y-3">
                {rules.map((rule) => {
                  const key = `${activeTab}-${rule.id}`;
                  const checked = checkedItems[key];
                  return (
                    <div
                      key={rule.id}
                      onClick={() => toggleCheck(key)}
                      className={`flex items-start gap-3 p-4 rounded-xl border cursor-pointer transition-all ${
                        checked
                          ? "bg-white/3 border-white/8 opacity-60"
                          : "bg-white/2 border-white/5 hover:border-white/10 hover:bg-white/4"
                      }`}
                    >
                      <div className={`w-5 h-5 rounded flex items-center justify-center flex-shrink-0 mt-0.5 border transition-all ${
                        checked
                          ? "border-[oklch(0.75_0.2_145)] bg-[oklch(0.75_0.2_145)]"
                          : "border-white/20"
                      }`}>
                        {checked && <span className="text-[oklch(0.09_0.018_250)] text-xs font-bold">✓</span>}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span
                            className="text-[10px] font-bold font-['JetBrains_Mono'] px-1.5 py-0.5 rounded"
                            style={{
                              color: priorityColors[rule.priority],
                              background: priorityColors[rule.priority] + "15",
                            }}
                          >
                            {rule.indicator}
                          </span>
                          <span
                            className="text-[10px] font-['DM_Sans'] capitalize"
                            style={{ color: priorityColors[rule.priority] }}
                          >
                            {rule.priority}
                          </span>
                        </div>
                        <p className={`text-sm font-['DM_Sans'] leading-relaxed ${checked ? "line-through text-white/30" : "text-white/80"}`}>
                          {rule.rule}
                        </p>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-4 text-xs text-white/30 font-['DM_Sans']">
                Click rules to mark as reviewed for today's session
              </div>
            </div>

            {/* Daily checklist */}
            <div className="glass-card p-6">
              <div className="flex items-center gap-2 mb-5">
                <Clock className="w-5 h-5 text-[oklch(0.65_0.15_250)]" />
                <h3 className="font-['Syne'] font-bold text-white text-xl">Daily Schedule</h3>
              </div>
              <div className="space-y-2">
                {dailyChecklist.map((session, si) => (
                  <div key={si} className="border border-white/5 rounded-xl overflow-hidden">
                    <button
                      onClick={() => setExpandedSession(expandedSession === si ? null : si)}
                      className="w-full flex items-center justify-between p-4 hover:bg-white/3 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-2 h-2 rounded-full bg-[oklch(0.75_0.2_145)]" />
                        <span className="text-sm font-semibold text-white font-['DM_Sans']">{session.time}</span>
                      </div>
                      {expandedSession === si
                        ? <ChevronUp className="w-4 h-4 text-white/40" />
                        : <ChevronDown className="w-4 h-4 text-white/40" />
                      }
                    </button>
                    {expandedSession === si && (
                      <div className="px-4 pb-4 space-y-2">
                        {session.items.map((item, ii) => {
                          const key = `session-${si}-${ii}`;
                          const checked = checkedItems[key];
                          return (
                            <div
                              key={ii}
                              onClick={() => toggleCheck(key)}
                              className="flex items-center gap-2.5 cursor-pointer group"
                            >
                              <div className={`w-4 h-4 rounded border flex items-center justify-center flex-shrink-0 transition-all ${
                                checked ? "border-[oklch(0.75_0.2_145)] bg-[oklch(0.75_0.2_145)]" : "border-white/15 group-hover:border-white/30"
                              }`}>
                                {checked && <span className="text-[oklch(0.09_0.018_250)] text-[8px] font-bold">✓</span>}
                              </div>
                              <span className={`text-xs font-['DM_Sans'] ${checked ? "line-through text-white/25" : "text-white/60"}`}>
                                {item}
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Right — Emotion tracker + Journal */}
          <div className="space-y-5">
            {/* Emotion tracker */}
            <div className="glass-card p-6">
              <div className="flex items-center gap-2 mb-4">
                <Brain className="w-5 h-5" style={{ color: "#ffd700" }} />
                <h3 className="font-['Syne'] font-bold text-white text-sm">Emotion Tracker</h3>
              </div>
              <div className="space-y-3">
                {emotionScales.map((e) => (
                  <div key={e.emotion}>
                    <div className="flex justify-between items-center mb-1">
                      <span className="text-xs font-['DM_Sans'] text-white/70">{e.emotion}</span>
                      <span className="text-xs font-['JetBrains_Mono']" style={{ color: e.color }}>{e.value}/10</span>
                    </div>
                    <div className="h-1.5 bg-white/8 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{ width: `${e.value * 10}%`, background: e.color }}
                      />
                    </div>
                    <div className="text-[10px] text-white/30 font-['DM_Sans'] mt-0.5">{e.desc}</div>
                  </div>
                ))}
              </div>

              <div className="mt-4 p-3 rounded-lg" style={{ background: "rgba(255,82,82,0.06)", border: "1px solid rgba(255,82,82,0.15)" }}>
                <div className="flex items-center gap-1.5 mb-1">
                  <AlertTriangle className="w-3.5 h-3.5" style={{ color: "#ff5252" }} />
                  <span className="text-xs font-bold font-['DM_Sans']" style={{ color: "#ff5252" }}>Overtrading Warning</span>
                </div>
                <p className="text-[10px] text-white/40 font-['DM_Sans'] leading-relaxed">
                  If FOMO score exceeds 6/10 or you've taken more than 3 trades today, 
                  step away from the screen for 30 minutes.
                </p>
              </div>
            </div>

            {/* Journal template */}
            <div className="glass-card p-6">
              <div className="flex items-center gap-2 mb-4">
                <BookOpen className="w-5 h-5 text-[oklch(0.75_0.2_145)]" />
                <h3 className="font-['Syne'] font-bold text-white text-sm">Daily Journal Template</h3>
              </div>
              <div className="space-y-3">
                {journalTemplate.map((field) => (
                  <div key={field.label}>
                    <label className="text-[10px] text-white/40 font-['DM_Sans'] uppercase tracking-wider block mb-1">
                      {field.label}
                    </label>
                    <div className="p-2.5 rounded-lg bg-white/3 border border-white/5 text-xs text-white/50 font-['DM_Sans'] italic">
                      {field.placeholder}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Account targets */}
            <div className="glass-card p-6">
              <div className="flex items-center gap-2 mb-4">
                <Target className="w-5 h-5 text-[oklch(0.75_0.2_145)]" />
                <h3 className="font-['Syne'] font-bold text-white text-sm">$5,000 Account Targets</h3>
              </div>
              <div className="space-y-2">
                {[
                  { label: "Daily Goal", value: "+$75", sub: "1.5% per day", color: "#00e676" },
                  { label: "Daily Max Loss", value: "-$150", sub: "3% stop-trading rule", color: "#ff5252" },
                  { label: "Weekly Target", value: "+$300", sub: "6% weekly growth", color: "#00e676" },
                  { label: "Monthly Goal", value: "+$1,000", sub: "20% monthly target", color: "#ffd700" },
                ].map((t) => (
                  <div key={t.label} className="flex justify-between items-center py-2 border-b border-white/5 last:border-0">
                    <div>
                      <div className="text-xs font-semibold text-white font-['DM_Sans']">{t.label}</div>
                      <div className="text-[10px] text-white/35 font-['DM_Sans']">{t.sub}</div>
                    </div>
                    <div className="font-['JetBrains_Mono'] font-bold text-sm" style={{ color: t.color }}>
                      {t.value}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Journal visual */}
            <div className="glass-card overflow-hidden rounded-xl">
              <img
                src="https://d2xsxph8kpxj0f.cloudfront.net/310519663440931645/KxVyxevaWzqXpopedjvNdA/trader-journal-2BMXBVdWxZ3bGH7pBfzyKt.webp"
                alt="Trading Journal and Daily Plan"
                className="w-full h-44 object-cover"
              />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
