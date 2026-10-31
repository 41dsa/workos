/** Frontend gate for local-only developer surfaces. */
export function isDevToolPlaygroundEnabled(): boolean {
  const flag = process.env.NEXT_PUBLIC_ENABLE_DEV_TOOLS;
  if (flag === "0" || flag === "false") return false;
  if (flag === "1" || flag === "true") return true;
  // Default on in next dev; off for production builds unless explicitly enabled.
  return process.env.NODE_ENV !== "production";
}
