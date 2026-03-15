/* TradeX Pro Footer
   Design: Dark luxury minimal footer with disclaimer */

import { TrendingUp, Github, Twitter, Linkedin } from "lucide-react";

export default function Footer() {
  return (
    <footer className="border-t border-white/5 py-12 mt-8">
      <div className="container">
        <div className="grid md:grid-cols-3 gap-8 mb-8">
          {/* Brand */}
          <div>
            <div className="flex items-center gap-2.5 mb-3">
              <div className="w-8 h-8 rounded-lg bg-[oklch(0.75_0.2_145)] flex items-center justify-center">
                <TrendingUp className="w-4 h-4 text-[oklch(0.09_0.018_250)]" strokeWidth={2.5} />
              </div>
              <span className="font-['Syne'] font-bold text-lg text-white">
                TradeX<span className="text-[oklch(0.75_0.2_145)]">Pro</span>
              </span>
            </div>
            <p className="text-sm text-white/40 font-['DM_Sans'] leading-relaxed max-w-xs">
              A comprehensive trading platform showcase covering UI/UX design, 
              Flutter development, algorithmic trading, and professional trading plans.
            </p>
          </div>

          {/* Sections */}
          <div>
            <h4 className="font-['Syne'] font-bold text-white text-sm mb-3">Sections</h4>
            <ul className="space-y-2">
              {[
                { label: "Dashboard UI", href: "#dashboard" },
                { label: "Flutter Roadmap", href: "#roadmap" },
                { label: "Trading Bot", href: "#bot" },
                { label: "Trading Plan", href: "#plan" },
              ].map((link) => (
                <li key={link.label}>
                  <a
                    href={link.href}
                    className="text-sm text-white/40 hover:text-white transition-colors font-['DM_Sans']"
                    onClick={(e) => {
                      e.preventDefault();
                      document.querySelector(link.href)?.scrollIntoView({ behavior: "smooth" });
                    }}
                  >
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </div>

          {/* Tech stack */}
          <div>
            <h4 className="font-['Syne'] font-bold text-white text-sm mb-3">Built With</h4>
            <div className="flex flex-wrap gap-2">
              {["React 19", "TypeScript", "Tailwind 4", "Recharts", "Framer Motion"].map((tech) => (
                <span
                  key={tech}
                  className="px-2.5 py-1 rounded-lg text-xs text-white/50 font-['JetBrains_Mono']"
                  style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.06)" }}
                >
                  {tech}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Disclaimer */}
        <div className="border-t border-white/5 pt-6">
          <div className="p-4 rounded-xl mb-6" style={{ background: "rgba(255,215,0,0.04)", border: "1px solid rgba(255,215,0,0.1)" }}>
            <p className="text-xs text-white/35 font-['DM_Sans'] leading-relaxed">
              <span className="text-yellow-400/60 font-semibold">Disclaimer:</span>{" "}
              This website is for educational and demonstration purposes only. Nothing on this site constitutes 
              financial advice. Trading cryptocurrencies and stocks involves significant risk of loss. 
              Past performance is not indicative of future results. Always conduct your own research and 
              consult a licensed financial advisor before making investment decisions.
            </p>
          </div>

          <div className="flex flex-col md:flex-row justify-between items-center gap-4">
            <p className="text-xs text-white/25 font-['DM_Sans']">
              © 2026 TradeX Pro. All rights reserved. Educational use only.
            </p>
            <div className="flex items-center gap-3">
              {[Github, Twitter, Linkedin].map((Icon, i) => (
                <button
                  key={i}
                  className="w-8 h-8 rounded-lg flex items-center justify-center text-white/30 hover:text-white hover:bg-white/8 transition-all"
                >
                  <Icon className="w-4 h-4" />
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
