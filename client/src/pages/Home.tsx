/* TradeX Pro — Main Page
   Design: Dark Luxury Trading — assembles all sections
   Sections: Hero → Dashboard → Flutter Roadmap → Trading Bot → Trading Plan → Footer */

import Navbar from "@/components/Navbar";
import HeroSection from "@/components/HeroSection";
import DashboardSection from "@/components/DashboardSection";
import FlutterRoadmapSection from "@/components/FlutterRoadmapSection";
import TradingBotSection from "@/components/TradingBotSection";
import TradingPlanSection from "@/components/TradingPlanSection";
import StatsBar from "@/components/StatsBar";
import Footer from "@/components/Footer";

export default function Home() {
  return (
    <div className="min-h-screen bg-[oklch(0.09_0.018_250)] text-white">
      <Navbar />
      <HeroSection />

      {/* Divider */}
      <div className="h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />

      <StatsBar />

      {/* Divider */}
      <div className="h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />

      <DashboardSection />

      {/* Divider */}
      <div className="h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />

      <FlutterRoadmapSection />

      {/* Divider */}
      <div className="h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />

      <TradingBotSection />

      {/* Divider */}
      <div className="h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />

      <TradingPlanSection />

      <Footer />
    </div>
  );
}
