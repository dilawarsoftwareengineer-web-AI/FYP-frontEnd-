/**
 * The API stores every time in UTC, but SQLite drops the zone when reading it back, so the value arrives as
 * "2026-12-27T09:55:00" and the browser would read it as local time. Mark such values as UTC.
 * Values that already carry a zone (PostgreSQL), dates without a time and other text are left alone.
 */
const TIME_KEY = /(_at|_by|_start)$|^(start|end)$/;
const NO_ZONE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/;

const reviveUtc = (key: string, value: unknown) =>
  typeof value === "string" && TIME_KEY.test(key) && NO_ZONE.test(value) ? `${value}Z` : value;

/** JSON.parse for API and chat socket payloads. */
export const parseApiJson = (text: string): unknown => JSON.parse(text, reviveUtc);
