"use client";
import { motion, useReducedMotion } from "motion/react";
import type { ReactNode } from "react";

export function Reveal({ children, className }: { children: ReactNode; className?: string }) {
  const reduced = useReducedMotion();
  return <motion.div className={className} initial={false}
    animate={reduced ? undefined : { y: [6, 0] }} transition={{ duration: 0.36 }}>
    {children}
  </motion.div>;
}
