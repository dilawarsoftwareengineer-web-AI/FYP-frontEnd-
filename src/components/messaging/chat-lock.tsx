"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { chatKeyApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { createIdentity, deviceKeys, MIN_PASSPHRASE, unlockIdentity, type Identity } from "@/lib/e2e";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ErrorState, InlineAlert, Skeleton } from "@/components/shared/states";

/** The signed-in user's chat identity: unlocked on this device, or the step needed to unlock it. */
export function useChatIdentity(userId: number | undefined) {
  const q = useQuery({ queryKey: ["chat-key", userId], queryFn: () => chatKeyApi.mine(), enabled: userId !== undefined });
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    if (userId === undefined) return;
    let live = true;
    deviceKeys.load(userId).then((saved) => {
      if (!live) return;
      if (saved) setIdentity(saved);
      setChecked(true);
    });
    return () => {
      live = false;
    };
  }, [userId]);

  // A key saved on this device is only usable while it is still the account's current key.
  const current = identity && q.data?.exists && q.data.public_key === identity.publicKey ? identity : null;
  return {
    identity: current,
    stored: q.data?.exists ? q.data : null,
    pending: userId === undefined || q.isPending || !checked,
    error: q.error,
    retry: () => q.refetch(),
    async adopt(next: Identity) {
      await deviceKeys.save(userId!, next);
      await q.refetch();
      setIdentity(next);
    },
  };
}

type Chat = ReturnType<typeof useChatIdentity>;

export function ChatLock({ chat }: { chat: Chat }) {
  const [passphrase, setPassphrase] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [resetting, setResetting] = useState(false);

  if (chat.pending) return <Skeleton className="m-4 h-32" />;
  if (chat.error) return <div className="p-4"><ErrorState title="Could not load secure chat" error={chat.error} onRetry={chat.retry} /></div>;
  const creating = !chat.stored || resetting;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (creating && passphrase.length < MIN_PASSPHRASE) return setError(`Use at least ${MIN_PASSPHRASE} characters.`);
    if (creating && passphrase !== repeat) return setError("The two passphrases do not match.");
    setBusy(true);
    try {
      if (creating) {
        const { identity, stored } = await createIdentity(passphrase);
        await chatKeyApi.save(stored);
        await chat.adopt(identity);
      } else {
        let identity: Identity;
        try {
          identity = await unlockIdentity(passphrase, chat.stored!);
        } catch {
          return setError("That passphrase is not correct.");
        }
        await chat.adopt(identity);
      }
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto w-full max-w-sm space-y-3 p-4" aria-labelledby="chat-lock-title">
      <h2 id="chat-lock-title" className="text-base font-semibold text-ink">
        {creating ? "Set up secure chat" : "Unlock your messages"}
      </h2>
      <p className="text-sm text-muted">
        {creating
          ? "Messages are end-to-end encrypted. Choose a chat passphrase; we never receive it and cannot recover it."
          : "Enter your chat passphrase to read and send messages on this device."}
      </p>
      {resetting && <InlineAlert tone="danger" role="status" title="A new key means you will no longer be able to read your earlier messages." />}
      <Input label="Chat passphrase" type="password" autoComplete={creating ? "new-password" : "current-password"} value={passphrase} onChange={(e) => setPassphrase(e.target.value)} />
      {creating && <Input label="Repeat chat passphrase" type="password" autoComplete="new-password" value={repeat} onChange={(e) => setRepeat(e.target.value)} />}
      {error && <InlineAlert tone="danger" title={error} />}
      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" loading={busy} loadingLabel="Working">{creating ? "Create chat key" : "Unlock"}</Button>
        {chat.stored && (
          <Button type="button" variant="ghost" onClick={() => { setResetting(!resetting); setError(null); }}>
            {resetting ? "Cancel" : "Forgot passphrase?"}
          </Button>
        )}
      </div>
    </form>
  );
}
