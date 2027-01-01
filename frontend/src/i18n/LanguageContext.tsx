import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import type { Locale } from "../types/emergency";
import { T } from "./translations";

const Ctx = createContext<{ locale: Locale; setLocale: (l: Locale) => void } | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>("fr");

  useEffect(() => {
    document.documentElement.lang = locale === "darija" ? "ary" : locale;
    document.documentElement.dir = T[locale].dir;
  }, [locale]);

  return <Ctx.Provider value={{ locale, setLocale }}>{children}</Ctx.Provider>;
}

export function useLanguage() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("LanguageProvider manquant");
  return { ...ctx, t: T[ctx.locale] };
}