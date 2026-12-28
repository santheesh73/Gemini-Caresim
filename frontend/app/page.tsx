import Link from "next/link";
import { ArrowRight, AudioLines, HeartHandshake, MessageCircle, ShieldCheck } from "lucide-react";
import { Portrait } from "@/components/shell";
import { Reveal } from "@/components/reveal";
import { Button } from "@/components/ui/button";

const pillars = [
  { title: "Listen with empathy", description: "Hear what matters to Margaret and respond to her concerns in your own words.", icon: MessageCircle },
  { title: "Respect consent", description: "Ask before acting, offer meaningful choices and make room for a refusal.", icon: ShieldCheck },
  { title: "Care with dignity", description: "Protect privacy and independence while letting Margaret set the pace.", icon: HeartHandshake },
];

export default function Home() {
  return <>
    <section className="wrap hero">
      <Reveal className="hero-copy">
        <p className="eyebrow"><span className="dot"/> Voice-first training simulator</p>
        <h1>Practise with empathy.<br/><em>Care with dignity.</em></h1>
        <p className="hero-lead">A conversation with Margaret helps you practise listening, asking permission and respecting a resident’s choices.</p>
        <div className="hero-actions">
          <Button asChild><Link href="/briefing">Start simulation <ArrowRight size={18}/></Link></Button>
          <Link className="text-link" href="#approach">Explore the approach</Link>
        </div>
        <p className="fine"><ShieldCheck size={16}/> Fictional scenario <span>·</span> Text fallback available</p>
      </Reveal>
      <div className="hero-visual">
        <Portrait priority />
        <div className="portrait-label"><b>Margaret, 82</b><span>Fictional resident</span></div>
        <div className="quote-card"><span className="quote-icon"><AudioLines size={22}/></span>
          <p>“I don’t think I want a shower today, dear.”</p>
        </div>
      </div>
    </section>
    <section className="approach" id="approach"><div className="wrap">
      <p className="eyebrow">The learning goals</p>
      <h2>Let Margaret set the pace.</h2>
      <div className="pillars">{pillars.map(({ title, description, icon: Icon }) =>
        <article className="card pillar" key={title}><Icon size={25}/><h3>{title}</h3><p>{description}</p></article>)}</div>
    </div></section>
    <section className="wrap privacy-strip"><ShieldCheck size={30}/><div><h3>A place to practise</h3>
      <p>Use fictional details only. You can stop at any time. CareSim AI keeps transcripts temporarily and does not record audio. Your browser’s speech service may process microphone audio.</p></div></section>
  </>;
}
