/** Client-side guard for BR-15: detect CNIC-like numbers before sending text to the assistant. */
const CNIC_LIKE = /\b\d{5}-?\d{7}-?\d\b/;

export function containsPrivateData(text: string): boolean {
  return CNIC_LIKE.test(text);
}
