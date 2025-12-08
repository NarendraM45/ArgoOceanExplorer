// Centralized configuration for backend URL
// Prefer a public env var so both server and client-side code can access it.

export function getBackendUrl(): string {
  const raw =
    process.env.NEXT_PUBLIC_BACKEND_URL ||
    process.env.BACKEND_URL ||
    "http://localhost:8000";
  // Remove any trailing slashes for clean path joining
  return raw.replace(/\/+$/, "");
}

export const BACKEND_URL = getBackendUrl();
