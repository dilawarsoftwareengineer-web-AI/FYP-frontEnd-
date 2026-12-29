"use client";

import Link from "next/link";
import { PageHeader } from "@/components/shared/misc";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";
import { useAuth } from "@/providers/auth-provider";
import { FaqAccordion } from "@/app/(marketing)/_components/faq-accordion";
import { FAQ_BUSINESS, FAQ_GENERAL, FAQ_INVESTOR } from "@/app/(marketing)/_components/faq-data";

/** The published answers, inside the workspace: general ones plus those for the signed-in role. */
export default function HelpPage() {
  const { user } = useAuth();
  const groups = [
    { id: "help-general", title: "General", items: FAQ_GENERAL },
    ...(user?.role === "business" ? [{ id: "help-role", title: "For businesses", items: FAQ_BUSINESS }] : []),
    ...(user?.role === "investor" ? [{ id: "help-role", title: "For investors", items: FAQ_INVESTOR }] : []),
  ];
  return (
    <>
      <PageHeader title="Help" description="Answers about accounts, verification, matching and privacy." />
      <div className="max-w-3xl space-y-4">
        {groups.map((g) => (
          <Card key={g.id} aria-labelledby={g.id}>
            <CardHeader titleId={g.id} title={g.title} />
            <CardContent>
              <FaqAccordion items={g.items} />
            </CardContent>
          </Card>
        ))}
        <Link href="/contact" className={buttonClasses("secondary")}>Contact the operator</Link>
      </div>
    </>
  );
}
