import { Bell, FileCheck2, MessageSquare, ShieldCheck, Star } from "lucide-react";
import { cn } from "@/lib/utils";

/** Illustrated, deliberately anonymous portraits: no photographs of real or invented people. */
function Portrait({ variant }: { variant: number }) {
  const [from, to, skin, hair] = (
    [
      ["#f4d8b9", "#b58aef", "#c98f6b", "#241a2e"],
      ["#9fc4f2", "#5824a8", "#e2b08c", "#2b1d18"],
      ["#e7c3f5", "#7026c8", "#8d5a41", "#14101c"],
      ["#f8cfae", "#8a45d4", "#d9a07c", "#4a2c22"],
      ["#cbb3f0", "#31175f", "#b77d5b", "#17121f"],
    ] as const
  )[variant % 5];
  const id = `vb-portrait-${variant}`;
  return (
    <svg viewBox="0 0 64 64" className="size-full" aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor={from} />
          <stop offset="1" stopColor={to} />
        </linearGradient>
      </defs>
      <rect width="64" height="64" fill={`url(#${id})`} />
      {variant % 2 === 1 && <path d="M18 30c0-13 6-19 14-19s14 6 14 19v13H18z" fill={hair} />}
      <path d="M11 64c1-13 10-19 21-19s20 6 21 19z" fill="#101323" />
      <path d="M27 36h10v12c-2 3-8 3-10 0z" fill={skin} />
      <ellipse cx="32" cy="29" rx="11" ry="13" fill={skin} />
      <path d="M20.5 28c-1-10 4.500-16 12-16 7 0 12.500 5 11 16-1.500-6-4-8-6-9-4 3-11 4-15 3.500-1 1.500-1.700 3-2 5.500z" fill={hair} />
    </svg>
  );
}

type Spot = { x: number; y: number; delay: number };

const PEOPLE: (Spot & { variant: number; size: string })[] = [
  { x: 68, y: 12, delay: 0, variant: 0, size: "size-[13%]" },
  { x: 14, y: 36, delay: 1.4, variant: 1, size: "size-[13%]" },
  { x: 87, y: 40, delay: 2.6, variant: 2, size: "size-[13%]" },
  { x: 26, y: 72, delay: 0.8, variant: 3, size: "size-[13%]" },
  { x: 67, y: 87, delay: 2, variant: 4, size: "size-[13%]" },
];

const TILES: (Spot & { icon: typeof Bell })[] = [
  { x: 42, y: 24, delay: 1, icon: Bell },
  { x: 93, y: 62, delay: 0.4, icon: Star },
  { x: 74, y: 66, delay: 2.2, icon: MessageSquare },
  { x: 8, y: 58, delay: 1.8, icon: ShieldCheck },
];

const at = ({ x, y, delay }: Spot) => ({ left: `${x}%`, top: `${y}%`, animationDelay: `-${delay}s` });

/** Orbital rings with founders, investors and platform signals around the matching engine. Decorative. */
export function Orbit({ className }: { className?: string }) {
  return (
    <div className={cn("relative mx-auto aspect-square w-full max-w-[540px]", className)} role="img" aria-label="Founders and investors connected through AI-powered matching, Trust Scores and verified documents">
      <div aria-hidden>
        {["inset-0", "inset-[12.5%]", "inset-[25%]"].map((inset) => (
          <span key={inset} className={cn("absolute rounded-full border border-white/18", inset)} />
        ))}
        <span className="absolute inset-[30%] rounded-full bg-white/10 blur-2xl" />

        <div className="absolute inset-0 flex flex-col items-center justify-center text-center text-white">
          <p className="font-display text-[clamp(1.75rem,7vw,2.75rem)] leading-none font-extrabold">AI</p>
          <p className="mt-1 text-[clamp(0.75rem,3vw,1rem)] font-semibold">Powered Matching</p>
          <p className="mt-0.5 hidden text-xs text-white/75 sm:block">with reasons you can read</p>
        </div>

        {PEOPLE.map((p) => (
          <span key={p.variant} style={at(p)} className={cn("vb-float absolute overflow-hidden rounded-full border-2 border-white/70 shadow-[0_0_28px_rgb(181_138_239/0.75)]", p.size)}>
            <Portrait variant={p.variant} />
          </span>
        ))}
        {TILES.map(({ icon: Icon, ...t }, i) => (
          <span key={i} style={at(t)} className="vb-float absolute flex size-[9.5%] items-center justify-center rounded-[28%] border border-white/12 bg-navy/85 text-white shadow-lg backdrop-blur-sm">
            <Icon className="size-[46%]" strokeWidth={1.75} />
          </span>
        ))}

        <span style={at({ x: 25, y: 17, delay: 2.4 })} className="vb-float absolute flex items-center gap-2 rounded-full border border-white/25 bg-navy/75 py-1.5 pr-3 pl-2 text-xs font-semibold whitespace-nowrap text-white shadow-lg backdrop-blur-md">
          <ShieldCheck className="size-4 text-champagne" /> Trust Score
        </span>
        <span style={at({ x: 47, y: 79, delay: 3.2 })} className="vb-float absolute flex items-center gap-2 rounded-full border border-white/25 bg-navy/75 py-1.5 pr-3 pl-2 text-xs font-semibold whitespace-nowrap text-white shadow-lg backdrop-blur-md">
          <FileCheck2 className="size-4 text-lavender" /> Verified documents
        </span>
      </div>
    </div>
  );
}
