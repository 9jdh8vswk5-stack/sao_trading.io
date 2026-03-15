/* TradeX Pro Hero Section
   Design: Split layout — left editorial text, right phone mockup with glow
   Background: Abstract dark with neon particles
   Typography: Syne 800 for headline, DM Sans for body */

import { ArrowRight, Shield, Zap, BarChart2 } from "lucide-react";

const tickers = [
  { symbol: "BTC/USD", price: "84,231.50", change: "+2.15%", up: true },
  { symbol: "ETH/USD", price: "3,847.20", change: "+1.82%", up: true },
  { symbol: "SOL/USD", price: "182.45", change: "-0.94%", up: false },
  { symbol: "BNB/USD", price: "612.30", change: "+0.67%", up: true },
  { symbol: "XRP/USD", price: "0.8821", change: "-1.23%", up: false },
  { symbol: "ADA/USD", price: "0.6134", change: "+3.41%", up: true },
  { symbol: "AVAX/USD", price: "38.92", change: "+1.05%", up: true },
  { symbol: "DOGE/USD", price: "0.1842", change: "-2.17%", up: false },
];

const stats = [
  { label: "Active Traders", value: "2.4M+" },
  { label: "Daily Volume", value: "$8.2B" },
  { label: "Assets Listed", value: "350+" },
];

export default function HeroSection() {
  const handleScroll = (href: string) => {
    const el = document.querySelector(href);
    if (el) el.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <section className="relative min-h-screen flex flex-col overflow-hidden">
      {/* Background */}
      <div
        className="absolute inset-0 bg-cover bg-center bg-no-repeat"
        style={{
          backgroundImage: `url(https://d2xsxph8kpxj0f.cloudfront.net/310519663440931645/KxVyxevaWzqXpopedjvNdA/hero-bg-abstract-doX4CTCsQLomVbK5Vr8KcP.webp)`,
        }}
      />
      <div className="absolute inset-0 bg-gradient-to-b from-[oklch(0.09_0.018_250/70%)] via-[oklch(0.09_0.018_250/50%)] to-[oklch(0.09_0.018_250)]" />

      {/* Ticker tape */}
      <div className="relative z-10 mt-16 overflow-hidden border-y border-white/5 bg-[oklch(0.09_0.018_250/80%)] backdrop-blur-sm py-2.5">
        <div className="flex ticker-tape whitespace-nowrap">
          {[...tickers, ...tickers].map((t, i) => (
            <span key={i} className="inline-flex items-center gap-2 px-6 font-['JetBrains_Mono'] text-xs">
              <span className="text-white/50">{t.symbol}</span>
              <span className="text-white font-semibold">${t.price}</span>
              <span className={t.up ? "text-[oklch(0.75_0.2_145)]" : "text-[oklch(0.65_0.22_25)]"}>
                {t.change}
              </span>
              <span className="text-white/20 mx-2">|</span>
            </span>
          ))}
        </div>
      </div>

      {/* Main hero content */}
      <div className="relative z-10 flex-1 flex items-center">
        <div className="container">
          <div className="grid lg:grid-cols-2 gap-12 lg:gap-16 items-center py-16 lg:py-20">
            {/* Left — Text content */}
            <div className="space-y-8">
              {/* Badge */}
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[oklch(0.75_0.2_145/10%)] border border-[oklch(0.75_0.2_145/25%)]">
                <span className="w-1.5 h-1.5 rounded-full bg-[oklch(0.75_0.2_145)] live-dot" />
                <span className="text-[oklch(0.75_0.2_145)] text-xs font-semibold tracking-wider uppercase font-['DM_Sans']">
                  Live Markets — Build Your Edge
                </span>
              </div>

              {/* Headline */}
              <div className="space-y-3">
                <h1 className="font-['Syne'] font-extrabold text-5xl lg:text-6xl xl:text-7xl leading-[1.05] text-white">
                  Trade Smarter.
                  <br />
                  <span className="gradient-text-green">Build Faster.</span>
                  <br />
                  <span className="text-[oklch(0.6_0.01_250)]">Win Bigger.</span>
                </h1>
              </div>

              {/* Description */}
              <p className="text-[oklch(0.65_0.01_250)] text-lg leading-relaxed max-w-lg font-['DM_Sans']">
                A complete trading ecosystem — from a high-fidelity mobile dashboard to
                algorithmic bots and professional trading plans. Everything you need to
                dominate the markets.
              </p>

              {/* Feature pills */}
              <div className="flex flex-wrap gap-2">
                {[
                  { icon: BarChart2, label: "Real-time Charts" },
                  { icon: Zap, label: "Algo Trading Bot" },
                  { icon: Shield, label: "KYC/AML Compliant" },
                ].map(({ icon: Icon, label }) => (
                  <div key={label} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white/5 border border-white/8 text-sm text-white/70 font-['DM_Sans']">
                    <Icon className="w-3.5 h-3.5 text-[oklch(0.75_0.2_145)]" />
                    {label}
                  </div>
                ))}
              </div>

              {/* CTAs */}
              <div className="flex flex-wrap gap-4">
                <button
                  onClick={() => handleScroll("#dashboard")}
                  className="flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] font-semibold hover:bg-[oklch(0.82_0.18_145)] transition-all glow-green font-['DM_Sans'] group"
                >
                  Explore Dashboard
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                </button>
                <button
                  onClick={() => handleScroll("#roadmap")}
                  className="flex items-center gap-2 px-6 py-3.5 rounded-xl border border-white/15 text-white/80 hover:bg-white/5 hover:text-white transition-all font-['DM_Sans']"
                >
                  View Roadmap
                </button>
              </div>

              {/* Stats */}
              <div className="flex gap-8 pt-2">
                {stats.map((s) => (
                  <div key={s.label}>
                    <div className="font-['Syne'] font-bold text-2xl text-white">{s.value}</div>
                    <div className="text-xs text-[oklch(0.55_0.01_250)] font-['DM_Sans'] mt-0.5">{s.label}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right — Phone mockup */}
            <div className="flex justify-center lg:justify-end">
              <div className="relative">
                {/* Glow behind phone */}
                <div className="absolute inset-0 blur-3xl bg-[oklch(0.75_0.2_145/20%)] scale-75 rounded-full" />
                <img
                  src="https://d2xsxph8kpxj0f.cloudfront.net/310519663440931645/KxVyxevaWzqXpopedjvNdA/hero-phone-mockup-XxLDhy78gp5aQfJdBXqgAr.webp"
                  alt="TradeX Pro Mobile App — Bitcoin Dashboard"
                  className="relative z-10 w-64 lg:w-80 xl:w-96 drop-shadow-2xl"
                  style={{ filter: "drop-shadow(0 0 40px oklch(0.75 0.2 145 / 25%))" }}
                />

                {/* Floating stat cards */}
                <div className="absolute top-16 -left-8 lg:-left-16 glass-card px-4 py-3 z-20 min-w-[140px]">
                  <div className="text-xs text-[oklch(0.55_0.01_250)] font-['DM_Sans']">24h Volume</div>
                  <div className="font-['JetBrains_Mono'] font-bold text-white text-sm mt-0.5">$2.84B</div>
                  <div className="text-xs text-[oklch(0.75_0.2_145)] font-['DM_Sans']">↑ 12.4%</div>
                </div>

                <div className="absolute bottom-24 -right-6 lg:-right-12 glass-card px-4 py-3 z-20 min-w-[140px]">
                  <div className="text-xs text-[oklch(0.55_0.01_250)] font-['DM_Sans']">Portfolio P&L</div>
                  <div className="font-['JetBrains_Mono'] font-bold text-[oklch(0.75_0.2_145)] text-sm mt-0.5">+$4,821.30</div>
                  <div className="text-xs text-[oklch(0.55_0.01_250)] font-['DM_Sans']">This month</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
