import { Mail } from "lucide-react";
import { InlineAlert } from "@/components/shared/states";
import { ContactForm } from "./contact-form";

export const metadata = { title: "Contact" };

export default function ContactPage() {
  const email = process.env.NEXT_PUBLIC_CONTACT_EMAIL;
  return (
    <div className="mx-auto max-w-(--container-content) px-4 py-12 sm:px-6 lg:px-8 lg:py-20">
      <div className="grid gap-10 lg:grid-cols-[1fr_1.4fr] lg:gap-16">
        <div>
          <p className="text-sm font-medium text-primary">Contact</p>
          <h1 className="mt-1 text-[1.875rem] leading-[2.375rem] font-semibold tracking-tight text-ink lg:text-3xl">Contact the VentureBridge team</h1>
          <p className="mt-3 text-md text-ink-2">For account, verification or data-deletion requests, contact the platform operator.</p>
          {email && (
            <p className="mt-6 flex items-center gap-2 text-md">
              <Mail className="size-4 text-muted" aria-hidden />
              <a className="text-primary underline underline-offset-2" href={`mailto:${email}`}>{email}</a>
            </p>
          )}
          <h2 className="mt-8 text-md font-semibold text-ink">Signed-in users</h2>
          <p className="mt-1 text-md text-ink-2">If you have an account, you can also use the AI assistant for navigation questions from your dashboard.</p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-5 sm:p-8">
          <h2 className="mb-5 text-lg font-semibold text-ink">Send a message</h2>
          {email ? (
            <ContactForm to={email} />
          ) : (
            <InlineAlert tone="info" title="Contact address not configured">
              The contact address is set by the deploying organisation (NEXT_PUBLIC_CONTACT_EMAIL) and is not set in this environment.
            </InlineAlert>
          )}
        </div>
      </div>
    </div>
  );
}
