import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight, HeartHandshake } from "lucide-react";
import type { ReactNode } from "react";

export function Brand() {
  return <Link href="/" className="brand" aria-label="CareSim AI home">
    <span className="brand-icon"><HeartHandshake size={21} strokeWidth={1.65}/></span>
    CareSim<span className="brand-ai">AI</span>
  </Link>;
}
export function Shell({ children }: { children: ReactNode }) {
  return <>
    <a className="skip" href="#main">Skip to content</a>
    <header className="site-header"><div className="wrap header-row">
      <Brand />
      <nav aria-label="Main navigation"><Link href="/#approach">Our approach</Link>
        <Link className="nav-cta" href="/briefing">Start simulation <ArrowUpRight size={15}/></Link></nav>
    </div></header>
    <main id="main">{children}</main>
    <footer className="site-footer"><div className="wrap footer-row">
      <Brand/><span>Fictional scenarios for healthcare communication practice.</span>
    </div></footer>
  </>;
}
export function Portrait({ className = "", priority = false }: { className?: string; priority?: boolean }) {
  return <div className={`portrait ${className}`}>
    <Image src="/images/margaret.webp" alt="AI-generated portrait of Margaret, a fictional resident"
      fill priority={priority} sizes="(max-width: 760px) 100vw, 520px" />
  </div>;
}
export function Step({ current }: { current: 1 | 2 | 3 }) {
  return <ol className="steps" aria-label="Session progress">
    {["Briefing", "Simulation", "Reflection"].map((step, i) =>
      <li key={step} aria-current={current === i + 1 ? "step" : undefined}><span>{i + 1}</span>{step}</li>)}
  </ol>;
}
