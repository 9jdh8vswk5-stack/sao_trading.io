/* TradeX Pro Flutter Roadmap Section
   Design: Timeline layout with glassmorphism cards, code blocks, numbered steps
   Typography: Syne for headings, JetBrains Mono for code, DM Sans for body */

import { useState, useRef, useEffect } from "react";
import {
  Smartphone, Shield, Database, Globe, FolderOpen,
  CheckCircle2, AlertTriangle, Code2, Layers
} from "lucide-react";

const roadmapSteps = [
  {
    step: "01",
    icon: Smartphone,
    title: "Project Setup & Architecture",
    color: "oklch(0.75 0.2 145)",
    description: "Initialize your Flutter project with a clean, scalable architecture using the BLoC pattern for state management.",
    details: [
      "Run `flutter create tradex_pro --org com.tradex`",
      "Add flutter_bloc, get_it, injectable for DI",
      "Configure flavors: dev, staging, production",
      "Set up CI/CD with GitHub Actions or Codemagic",
    ],
    code: `flutter create tradex_pro \\
  --org com.tradex \\
  --platforms android,ios`,
  },
  {
    step: "02",
    icon: Globe,
    title: "Real-Time Market Data APIs",
    color: "oklch(0.78 0.15 85)",
    description: "Integrate professional-grade financial data APIs for live price feeds, historical data, and order book depth.",
    details: [
      "Alpha Vantage — Free tier, 500 req/day, stocks & crypto",
      "Polygon.io — WebSocket streams, $29/mo starter plan",
      "CoinGecko — Free crypto data, no API key needed",
      "Binance WebSocket — Real-time order book & trades",
    ],
    code: `// WebSocket connection to Binance
final channel = WebSocketChannel.connect(
  Uri.parse('wss://stream.binance.com:9443'
    '/ws/btcusdt@kline_1m'),
);`,
  },
  {
    step: "03",
    icon: Shield,
    title: "Firebase Authentication Flow",
    color: "oklch(0.65 0.15 250)",
    description: "Implement a secure multi-factor authentication system using Firebase Auth with email, Google, and biometric login.",
    details: [
      "firebase_auth + google_sign_in packages",
      "Email/password with email verification",
      "Biometric auth via local_auth package",
      "JWT token refresh with secure storage",
    ],
    code: `// Secure auth flow
final user = await FirebaseAuth.instance
  .signInWithEmailAndPassword(
    email: email,
    password: password,
  );
await user.user?.sendEmailVerification();`,
  },
  {
    step: "04",
    icon: Database,
    title: "Data Layer & Local Storage",
    color: "oklch(0.7 0.12 300)",
    description: "Build a robust offline-first data layer with Hive for local caching and Firestore for cloud sync.",
    details: [
      "Hive — Ultra-fast local NoSQL database",
      "Cloud Firestore — Real-time sync & offline support",
      "flutter_secure_storage — Encrypted key-value store",
      "Dio + Retrofit — Type-safe HTTP client with interceptors",
    ],
    code: `// Hive box for portfolio cache
final box = await Hive.openBox<Portfolio>(
  'portfolio',
  encryptionCipher: HiveAesCipher(key),
);`,
  },
  {
    step: "05",
    icon: AlertTriangle,
    title: "Legal Compliance (KYC/AML)",
    color: "oklch(0.65 0.22 25)",
    description: "Research and implement regulatory requirements before launching to real users. This is non-negotiable.",
    details: [
      "KYC — Identity verification via Jumio or Onfido SDK",
      "AML — Transaction monitoring with Chainalysis",
      "GDPR — Data residency, right to erasure, consent flows",
      "FinCEN MSB registration (US) or FCA authorization (UK)",
    ],
    code: `// Jumio KYC integration
final jumio = JumioSDK(
  apiToken: Env.jumioToken,
  apiSecret: Env.jumioSecret,
  dataCenter: JumioDataCenter.US,
);
await jumio.startVerification(userId);`,
  },
];

const folderStructure = `lib/
├── core/
│   ├── constants/          # App-wide constants
│   ├── errors/             # Failure classes
│   ├── network/            # Dio client, interceptors
│   └── utils/              # Formatters, validators
├── features/
│   ├── auth/
│   │   ├── data/           # Repositories, data sources
│   │   ├── domain/         # Entities, use cases
│   │   └── presentation/   # BLoC, pages, widgets
│   ├── dashboard/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   ├── trading/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   └── portfolio/
│       ├── data/
│       ├── domain/
│       └── presentation/
├── shared/
│   ├── widgets/            # Reusable UI components
│   └── theme/              # Colors, typography, spacing
└── main.dart`;

const apiComparison = [
  { name: "Alpha Vantage", type: "REST", cost: "Free / $50mo", data: "Stocks, Forex, Crypto", ws: false, best: "Beginners" },
  { name: "Polygon.io", type: "REST + WS", cost: "$29/mo+", data: "Stocks, Options, Crypto", ws: true, best: "Production" },
  { name: "CoinGecko", type: "REST", cost: "Free / $129mo", data: "Crypto only", ws: false, best: "Crypto apps" },
  { name: "Binance WS", type: "WebSocket", cost: "Free", data: "Crypto only", ws: true, best: "Real-time" },
];

export default function FlutterRoadmapSection() {
  const [activeStep, setActiveStep] = useState(0);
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

  return (
    <section id="roadmap" className="py-24 relative" ref={ref}>
      {/* Background gradient */}
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-[oklch(0.11_0.02_250/50%)] to-transparent pointer-events-none" />

      <div className="container relative">
        {/* Section header */}
        <div className={`text-center mb-16 transition-all duration-700 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[oklch(0.65_0.15_250/10%)] border border-[oklch(0.65_0.15_250/25%)] mb-4">
            <Smartphone className="w-3.5 h-3.5 text-[oklch(0.65_0.15_250)]" />
            <span className="text-[oklch(0.65_0.15_250)] text-xs font-semibold tracking-wider uppercase font-['DM_Sans']">
              Technical Roadmap
            </span>
          </div>
          <h2 className="font-['Syne'] font-extrabold text-4xl lg:text-5xl text-white mb-4">
            Build with{" "}
            <span className="gradient-text-gold">Flutter</span>
          </h2>
          <p className="text-[oklch(0.6_0.01_250)] text-lg max-w-2xl mx-auto font-['DM_Sans']">
            A step-by-step technical roadmap to build a production-ready cross-platform
            trading app — from project setup to legal compliance.
          </p>
        </div>

        <div className={`grid lg:grid-cols-5 gap-8 transition-all duration-700 delay-200 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          {/* Timeline steps — left sidebar */}
          <div className="lg:col-span-2 space-y-3">
            {roadmapSteps.map((step, i) => {
              const Icon = step.icon;
              return (
                <button
                  key={i}
                  onClick={() => setActiveStep(i)}
                  className={`w-full text-left p-4 rounded-xl border transition-all group ${
                    activeStep === i
                      ? "glass-card border-white/15 bg-white/5"
                      : "border-white/5 hover:border-white/10 hover:bg-white/3"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 transition-all"
                      style={{
                        background: activeStep === i ? `${step.color.replace("oklch", "oklch")}` : "oklch(1 0 0 / 5%)",
                        opacity: activeStep === i ? 1 : 0.7,
                      }}
                    >
                      <Icon
                        className="w-5 h-5"
                        style={{ color: activeStep === i ? "oklch(0.09 0.018 250)" : step.color }}
                      />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-0.5">
                        <span className="text-[10px] font-bold font-['JetBrains_Mono']" style={{ color: step.color }}>
                          {step.step}
                        </span>
                        {activeStep === i && (
                          <CheckCircle2 className="w-3 h-3 text-[oklch(0.75_0.2_145)]" />
                        )}
                      </div>
                      <div className={`text-sm font-semibold font-['DM_Sans'] transition-colors ${activeStep === i ? "text-white" : "text-white/60"}`}>
                        {step.title}
                      </div>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Step detail — right panel */}
          <div className="lg:col-span-3 space-y-4">
            {(() => {
              const step = roadmapSteps[activeStep];
              const Icon = step.icon;
              return (
                <>
                  <div className="glass-card p-6">
                    <div className="flex items-center gap-3 mb-4">
                      <div
                        className="w-12 h-12 rounded-xl flex items-center justify-center"
                        style={{ background: step.color }}
                      >
                        <Icon className="w-6 h-6 text-[oklch(0.09_0.018_250)]" />
                      </div>
                      <div>
                        <div className="text-xs font-['JetBrains_Mono'] mb-0.5" style={{ color: step.color }}>
                          Step {step.step}
                        </div>
                        <h3 className="font-['Syne'] font-bold text-white text-xl">{step.title}</h3>
                      </div>
                    </div>
                    <p className="text-[oklch(0.65_0.01_250)] font-['DM_Sans'] leading-relaxed mb-5">
                      {step.description}
                    </p>
                    <ul className="space-y-2">
                      {step.details.map((d, i) => (
                        <li key={i} className="flex items-start gap-2.5 text-sm font-['DM_Sans'] text-white/75">
                          <CheckCircle2 className="w-4 h-4 mt-0.5 flex-shrink-0" style={{ color: step.color }} />
                          {d}
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Code snippet */}
                  <div className="code-block p-4">
                    <div className="flex items-center gap-2 mb-3">
                      <Code2 className="w-4 h-4 text-[oklch(0.75_0.2_145)]" />
                      <span className="text-[oklch(0.5_0.01_250)] text-xs font-['DM_Sans']">Dart / Flutter</span>
                    </div>
                    <pre className="text-[oklch(0.75_0.2_145)] text-xs leading-relaxed overflow-x-auto">
                      <code>{step.code}</code>
                    </pre>
                  </div>
                </>
              );
            })()}
          </div>
        </div>

        {/* Folder structure + API comparison */}
        <div className={`grid lg:grid-cols-2 gap-6 mt-10 transition-all duration-700 delay-400 ${visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          {/* Folder structure */}
          <div className="glass-card p-6">
            <div className="flex items-center gap-2 mb-4">
              <FolderOpen className="w-5 h-5 text-[oklch(0.78_0.15_85)]" />
              <h3 className="font-['Syne'] font-bold text-white">Project Structure</h3>
            </div>
            <div className="code-block p-4">
              <pre className="text-[oklch(0.7_0.01_250)] text-xs leading-relaxed overflow-x-auto">
                <code>{folderStructure}</code>
              </pre>
            </div>
          </div>

          {/* API comparison */}
          <div className="glass-card p-6">
            <div className="flex items-center gap-2 mb-4">
              <Layers className="w-5 h-5 text-[oklch(0.65_0.15_250)]" />
              <h3 className="font-['Syne'] font-bold text-white">API Comparison</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs font-['DM_Sans']">
                <thead>
                  <tr className="border-b border-white/8">
                    {["Provider", "Type", "Cost", "Best For"].map((h) => (
                      <th key={h} className="text-left text-[oklch(0.5_0.01_250)] pb-2 pr-3 font-medium">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {apiComparison.map((api) => (
                    <tr key={api.name} className="border-b border-white/5 last:border-0">
                      <td className="py-2.5 pr-3 text-white font-semibold">{api.name}</td>
                      <td className="py-2.5 pr-3 text-[oklch(0.6_0.01_250)]">
                        <span className="flex items-center gap-1">
                          {api.type}
                          {api.ws && <span className="w-1.5 h-1.5 rounded-full bg-[oklch(0.75_0.2_145)]" />}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 font-['JetBrains_Mono'] text-[oklch(0.78_0.15_85)]">{api.cost}</td>
                      <td className="py-2.5 text-[oklch(0.6_0.01_250)]">{api.best}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-3 flex items-center gap-1.5 text-xs text-[oklch(0.5_0.01_250)] font-['DM_Sans']">
              <span className="w-1.5 h-1.5 rounded-full bg-[oklch(0.75_0.2_145)]" />
              WebSocket support for real-time streaming
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
