import BootstrapInit from "@/helper/BootstrapInit";
import RouteScrollToTop from "@/helper/RouteScrollToTop";
import LoadPhosphorIcons from "@/helper/LoadPhosphorIcons";
import Providers from "./providers";

import "./font.css";
import "./globals.scss";
import "./eduquill.scss";

export const metadata = {
  title: "EduQuill Lite — AI Tutoring & Assessment",
  description:
    "EduQuill Lite is an agentic AI-powered web platform for tutoring, quiz generation, and grading for inclusive, smart classrooms.",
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
