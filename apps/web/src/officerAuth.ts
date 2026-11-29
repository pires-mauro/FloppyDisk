export function officerAuthorization(officerId: string, password: string): string {
  const credentials = new TextEncoder().encode(`${officerId}:${password}`)
  return `Basic ${btoa(String.fromCharCode(...credentials))}`
}
