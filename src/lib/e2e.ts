/**
 * End-to-end encrypted chat (FR-8.4), using only the browser's WebCrypto.
 *
 * Each user has an ECDH P-256 key pair. The server keeps the public key and a copy of the private key that is
 * encrypted with a chat passphrase it never receives. Message key = HKDF-SHA256(ECDH shared secret), used with
 * AES-256-GCM. backend/scripts/chat_crypto.py mirrors this for demo data and tests.
 */

export interface StoredChatKey {
  public_key: string;
  wrapped_key: string;
  wrap_iv: string;
  salt: string;
  iterations: number;
}

export interface Envelope {
  ciphertext: string;
  iv: string;
  sender_key: string;
  recipient_key: string;
}

export interface Identity {
  publicKey: string;
  /** Non-extractable: page scripts can use it but cannot read it out. */
  privateKey: CryptoKey;
}

export const ITERATIONS = 600_000;
export const MIN_PASSPHRASE = 10;

const ECDH = { name: "ECDH", namedCurve: "P-256" } as const;
const text = new TextEncoder();

const toBase64 = (data: ArrayBuffer | Uint8Array) => {
  let out = "";
  for (const byte of new Uint8Array(data)) out += String.fromCharCode(byte);
  return btoa(out);
};
const fromBase64 = (value: string) => Uint8Array.from(atob(value), (c) => c.charCodeAt(0));

async function wrappingKey(passphrase: string, salt: Uint8Array<ArrayBuffer>, iterations: number) {
  const base = await crypto.subtle.importKey("raw", text.encode(passphrase), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt, iterations },
    base,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}

const importPrivate = (pkcs8: ArrayBuffer) => crypto.subtle.importKey("pkcs8", pkcs8, ECDH, false, ["deriveBits"]);

export async function createIdentity(passphrase: string): Promise<{ identity: Identity; stored: StoredChatKey }> {
  const pair = await crypto.subtle.generateKey(ECDH, true, ["deriveBits"]);
  const publicKey = toBase64(await crypto.subtle.exportKey("spki", pair.publicKey));
  const pkcs8 = await crypto.subtle.exportKey("pkcs8", pair.privateKey);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const wrapped = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await wrappingKey(passphrase, salt, ITERATIONS), pkcs8);
  return {
    identity: { publicKey, privateKey: await importPrivate(pkcs8) },
    stored: { public_key: publicKey, wrapped_key: toBase64(wrapped), wrap_iv: toBase64(iv), salt: toBase64(salt), iterations: ITERATIONS },
  };
}

/** Throws if the passphrase is wrong. */
export async function unlockIdentity(passphrase: string, stored: StoredChatKey): Promise<Identity> {
  const key = await wrappingKey(passphrase, fromBase64(stored.salt), stored.iterations);
  const pkcs8 = await crypto.subtle.decrypt({ name: "AES-GCM", iv: fromBase64(stored.wrap_iv) }, key, fromBase64(stored.wrapped_key));
  return { publicKey: stored.public_key, privateKey: await importPrivate(pkcs8) };
}

async function messageKey(privateKey: CryptoKey, peerKey: string) {
  const peer = await crypto.subtle.importKey("spki", fromBase64(peerKey), ECDH, false, []);
  const shared = await crypto.subtle.deriveBits({ name: "ECDH", public: peer }, privateKey, 256);
  const base = await crypto.subtle.importKey("raw", shared, "HKDF", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    { name: "HKDF", hash: "SHA-256", salt: new Uint8Array(0), info: text.encode("vb-chat-v1") },
    base,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}

/** Binds a ciphertext to its conversation and sender, so the server cannot move or re-attribute it. */
const context = (convId: number | string, senderId: number) => text.encode(`vb-e2e:${convId}:${senderId}`);

export async function encryptMessage(me: Identity, peerKey: string, convId: number | string, senderId: number, body: string): Promise<Envelope> {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ciphertext = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv, additionalData: context(convId, senderId) },
    await messageKey(me.privateKey, peerKey),
    text.encode(body),
  );
  return { ciphertext: toBase64(ciphertext), iv: toBase64(iv), sender_key: me.publicKey, recipient_key: peerKey };
}

/** Returns null if this key cannot read the message (for example after a chat key reset). */
export async function decryptMessage(me: Identity, envelope: Envelope, convId: number | string, senderId: number, mine: boolean): Promise<string | null> {
  try {
    const key = await messageKey(me.privateKey, mine ? envelope.recipient_key : envelope.sender_key);
    const plain = await crypto.subtle.decrypt(
      { name: "AES-GCM", iv: fromBase64(envelope.iv), additionalData: context(convId, senderId) },
      key,
      fromBase64(envelope.ciphertext),
    );
    return new TextDecoder().decode(plain);
  } catch {
    return null;
  }
}

/** The same short code on both sides; comparing it over another channel detects a substituted public key. */
export async function securityCode(a: string, b: string): Promise<string> {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", text.encode([a, b].sort().join("."))));
  return Array.from(digest.slice(0, 10), (byte) => byte.toString(16).padStart(2, "0"))
    .join("")
    .replace(/(.{4})(?=.)/g, "$1 ");
}

// ---------------- this device ----------------
function store<T>(mode: IDBTransactionMode, run: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open("vb-chat", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("keys");
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const tx = open.result.transaction("keys", mode);
      const request = run(tx.objectStore("keys"));
      tx.oncomplete = () => {
        open.result.close();
        resolve(request.result);
      };
      tx.onerror = () => reject(tx.error);
    };
  });
}

export const deviceKeys = {
  load: (userId: number) => store<Identity | undefined>("readonly", (s) => s.get(userId)).catch(() => undefined),
  save: (userId: number, identity: Identity) => store("readwrite", (s) => s.put(identity, userId)).catch(() => undefined),
  /** Called on sign-out so a shared computer keeps no chat keys. */
  clear: () => store("readwrite", (s) => s.clear()).catch(() => undefined),
};
