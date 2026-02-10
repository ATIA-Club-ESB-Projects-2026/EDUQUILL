import type { ReactNode } from "react";
import Breadcrumb from "@/components/Breadcrumb";
import FooterOne from "@/components/FooterOne";
import HeaderOne from "@/components/HeaderOne";
import Animation from "@/helper/Animation";

export default function TemplateShell({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <>
      <Animation />
      <HeaderOne />
      <Breadcrumb title={title} />
      <section className="py-120">
        <div className="container container--xl">{children}</div>
      </section>
      <FooterOne />
    </>
  );
}
