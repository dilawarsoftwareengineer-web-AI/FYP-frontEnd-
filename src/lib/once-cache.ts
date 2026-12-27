/**
 * Runs `work` once per key and reuses the result, including while it is still running. A `null` result is
 * not kept, so it is tried again next time. Used so that a new chat message does not decrypt the whole history.
 */
export function onceCache<T>() {
  const done = new Map<string, Promise<T | null>>();
  return (key: string, work: () => Promise<T | null>): Promise<T | null> => {
    let result = done.get(key);
    if (!result) {
      result = work().then((value) => {
        if (value === null) done.delete(key);
        return value;
      });
      done.set(key, result);
    }
    return result;
  };
}
