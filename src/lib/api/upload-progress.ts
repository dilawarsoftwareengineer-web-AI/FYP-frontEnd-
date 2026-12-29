/** A `fetch` for one upload that reports the share of bytes actually sent. Passed to apiRequest as
 *  `fetchImpl`, so CSRF, errors and session expiry behave exactly as for every other request. */
export function progressFetch(onProgress: (percent: number) => void): typeof fetch {
  return (input, init) => {
    // The CSRF bootstrap is a plain GET; only the upload itself needs XMLHttpRequest.
    if (init?.method !== "POST") return fetch(input, init);
    return new Promise<Response>((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", String(input));
      xhr.withCredentials = init.credentials === "include";
      for (const [k, v] of Object.entries((init.headers ?? {}) as Record<string, string>)) xhr.setRequestHeader(k, v);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100));
      };
      xhr.onload = () => {
        const requestId = xhr.getResponseHeader("x-request-id");
        resolve(new Response(xhr.status === 204 ? null : xhr.responseText, { status: xhr.status, headers: requestId ? { "x-request-id": requestId } : {} }));
      };
      xhr.onerror = () => reject(new TypeError("Network request failed"));
      xhr.send(init.body as XMLHttpRequestBodyInit);
    });
  };
}
