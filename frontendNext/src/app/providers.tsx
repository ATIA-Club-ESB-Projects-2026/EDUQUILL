"use client";

import { ReactNode } from "react";
import { SWRConfig } from "swr";
import { SettingsProvider } from "@/lib/settings";
import { AuthProvider } from "@/lib/authContext";

export default function Providers({ children }: { children: ReactNode }) {
  return (
    <SWRConfig
      value={{
        revalidateOnFocus: false,
        shouldRetryOnError: false,
      }}
    >
      <AuthProvider>
        <SettingsProvider>
          {children}
        </SettingsProvider>
      </AuthProvider>
    </SWRConfig>
  );
}