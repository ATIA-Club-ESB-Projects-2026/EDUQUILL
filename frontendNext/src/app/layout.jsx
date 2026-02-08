import BootstrapInit from "@/helper/BootstrapInit";
import RouteScrollToTop from "@/helper/RouteScrollToTop";
import LoadPhosphorIcons from "@/helper/LoadPhosphorIcons";
import Providers from "./providers";

import "./font.css";
import "./globals.scss";
import "./eduquill.scss";

export const metadata = {
  title: "EduQuill - AI Learning Assistant",
  description:
    "EduQuill is an AI-powered learning assistant with RAG chat, document management, and voice workflows backed by FastAPI.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body suppressHydrationWarning={true}>
        <BootstrapInit />
        <LoadPhosphorIcons />
        <RouteScrollToTop />
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
