"use client";

import { ReactNode } from "react";
import { SWRConfig } from "swr";
import { SettingsProvider } from "@/lib/settings";

export default function Providers({ children }: { children: ReactNode }) {
  return (
    <SWRConfig
      value={{
        revalidateOnFocus: false,
        shouldRetryOnError: false,
      }}
    >
      <SettingsProvider>
        {children}
      </SettingsProvider>
    </SWRConfig>
  );
}