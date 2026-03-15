/* TradeX Pro Navbar
   Design: Dark luxury — glassmorphism sticky nav with neon green brand accent
   Typography: Syne bold for logo, DM Sans for nav links */

import { useState, useEffect } from "react";
import { TrendingUp, Menu, X } from "lucide-react";

const navLinks = [
  { label: "Dashboard", href: "#dashboard" },
  { label: "Dev Roadmap", href: "#roadmap" },
  { label: "Trading Bot", href: "#bot" },
  { label: "Trading Plan", href: "#plan" },
];

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const handleNav = (href: string) => {
    setMobileOpen(false);
    const el = document.querySelector(href);
    if (el) el.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <nav
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled
          ? "bg-[oklch(0.09_0.018_250/90%)] backdrop-blur-xl border-b border-white/5 shadow-lg"
          : "bg-transparent"
      }`}
    >
      <div className="container">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <a
            href="#"
            className="flex items-center gap-2.5 group"
            onClick={(e) => { e.preventDefault(); window.scrollTo({ top: 0, behavior: "smooth" }); }}
          >
            <div className="w-8 h-8 rounded-lg bg-[oklch(0.75_0.2_145)] flex items-center justify-center glow-green group-hover:scale-110 transition-transform">
              <TrendingUp className="w-4 h-4 text-[oklch(0.09_0.018_250)]" strokeWidth={2.5} />
            </div>
            <span className="font-['Syne'] font-bold text-lg text-white tracking-tight">
              TradeX<span className="text-[oklch(0.75_0.2_145)]">Pro</span>
            </span>
          </a>

          {/* Desktop nav */}
          <div className="hidden md:flex items-center gap-1">
            {navLinks.map((link) => (
              <button
                key={link.label}
                onClick={() => handleNav(link.href)}
                className="px-4 py-2 text-sm text-[oklch(0.7_0.01_250)] hover:text-white transition-colors rounded-lg hover:bg-white/5 font-['DM_Sans']"
              >
                {link.label}
              </button>
            ))}
            <button
              onClick={() => handleNav("#dashboard")}
              className="ml-3 px-5 py-2 text-sm font-semibold rounded-lg bg-[oklch(0.75_0.2_145)] text-[oklch(0.09_0.018_250)] hover:bg-[oklch(0.82_0.18_145)] transition-all glow-green font-['DM_Sans']"
            >
              Get Started
            </button>
          </div>

          {/* Mobile toggle */}
          <button
            className="md:hidden p-2 text-white/70 hover:text-white"
            onClick={() => setMobileOpen(!mobileOpen)}
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      {mobileOpen && (
        <div className="md:hidden bg-[oklch(0.11_0.018_250/95%)] backdrop-blur-xl border-t border-white/5 px-4 py-4 space-y-1">
          {navLinks.map((link) => (
            <button
              key={link.label}
              onClick={() => handleNav(link.href)}
              className="block w-full text-left px-4 py-3 text-sm text-[oklch(0.7_0.01_250)] hover:text-white hover:bg-white/5 rounded-lg transition-colors font-['DM_Sans']"
            >
              {link.label}
            </button>
          ))}
        </div>
      )}
    </nav>
  );
}
