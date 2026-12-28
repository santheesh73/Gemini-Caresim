import { create } from "zustand";
import type { Credentials, Session } from "./api";

type Simulation = {
  access: Credentials | null;
  session: Session | null;
  localSupport: boolean;
  setSession: (session: Session) => void;
  setAccess: (access: Credentials | null) => void;
  setLocalSupport: (value: boolean) => void;
};
export const useSimulation = create<Simulation>((set) => ({
  access: null, session: null, localSupport: false,
  setSession: (session) => set({ session }),
  setAccess: (access) => set(access ? { access, localSupport: false } : { access, session: null, localSupport: false }),
  setLocalSupport: (localSupport) => set({ localSupport }),
}));
