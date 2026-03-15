/* TradeX Pro Stats Bar
   Design: Horizontal scrolling stats with neon accents
   Sits between Hero and Dashboard sections */

import { useRef, useEffect, useState } from "react";
import { TrendingUp, Users, Globe, Zap } from "lucide-react";

const stats = [
  { icon: TrendingUp, label: "Total Trading Volume", value: "$8.2B", sub: "24-hour period", color: "#00e676" },
  { icon: Users, label: "Active Traders", value: "2.4M+", sub: "Worldwide users", color: "#ffd700" },
  { icon: Globe, label: "Markets Covered", value: "350+", sub: "Crypto & stocks", color: "#00e676" },
  { icon: Zap, label: "Avg. Execution", value: "<12ms", sub: "Order latency", color: "#ffd700" },
];

export default function StatsBar() {
  const [visible, setVisible] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) setVisible(true); },
      { threshold: 0.2 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={ref} className="py-12 relative overflow-hidden">
      <div className="absolute inset-0" style={{ background: "linear-gradient(90deg, oklch(0.09 0.018 250), oklch(0.12 0.025 250), oklch(0.09 0.018 250))" }} />
      <div className="container relative">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
          {stats.map((s, i) => {
            const Icon = s.icon;
            return (
              <div
                key={s.label}
                className={`text-center transition-all duration-700 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-6"}`}
                style={{ transitionDelay: `${i * 100}ms` }}
              >
                <div
                  className="w-10 h-10 rounded-xl mx-auto mb-3 flex items-center justify-center"
                  style={{ background: s.color + "15", border: `1px solid ${s.color}25` }}
                >
                  <Icon className="w-5 h-5" style={{ color: s.color }} />
                </div>
                <div className="font-['Syne'] font-extrabold text-3xl text-white mb-0.5">{s.value}</div>
                <div className="text-sm font-semibold text-white/70 font-['DM_Sans']">{s.label}</div>
                <div className="text-xs text-white/30 font-['DM_Sans']">{s.sub}</div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
