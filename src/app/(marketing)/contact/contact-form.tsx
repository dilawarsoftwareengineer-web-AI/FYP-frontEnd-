"use client";

import { useState } from "react";
import { Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";

const TOPICS = [
  { value: "account", label: "Account" },
  { value: "verification", label: "Verification" },
  { value: "data-deletion", label: "Data deletion" },
  { value: "other", label: "Other" },
];

/**
 * There is no public contact API, so the form composes an email to the configured
 * operator address and opens the visitor's mail app. Nothing is sent by the site itself.
 */
export function ContactForm({ to }: { to: string }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [topic, setTopic] = useState("");
  const [message, setMessage] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (!name.trim()) errs.name = "Enter your name.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.email = "Enter a valid email address.";
    if (!topic) errs.topic = "Choose a topic.";
    if (message.trim().length < 10) errs.message = "Enter a message of at least 10 characters.";
    setErrors(errs);
    if (Object.keys(errs).length) {
      const first = Object.keys(errs)[0];
      document.getElementById(`contact-${first}`)?.focus();
      return;
    }
    const label = TOPICS.find((t) => t.value === topic)?.label ?? topic;
    const subject = encodeURIComponent(`[VentureBridge] ${label}`);
    const body = encodeURIComponent(`${message.trim()}\n\n${name.trim()}\n${email.trim()}`);
    window.location.href = `mailto:${to}?subject=${subject}&body=${body}`;
    toast.success("Email draft opened", { description: `Send it from your mail app to ${to}.` });
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Input id="contact-name" label="Name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} error={errors.name} required />
        <Input id="contact-email" label="Email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} error={errors.email} required />
      </div>
      <Select id="contact-topic" label="Topic" placeholder="Select a topic" options={TOPICS} value={topic} onChange={(e) => setTopic(e.target.value)} error={errors.topic} required />
      <Textarea id="contact-message" label="Message" rows={6} value={message} onChange={(e) => setMessage(e.target.value)} error={errors.message} required />
      <p className="text-sm text-muted">Do not include CNIC numbers or document images in your message.</p>
      <Button type="submit" icon={<Send className="size-4" aria-hidden />}>Open email draft</Button>
    </form>
  );
}
