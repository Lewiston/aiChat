// The backend's address: set VITE_API_URL in Vercel (or in frontend/.env for local dev,
// e.g. VITE_API_URL=http://localhost:5000).
const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

// The backend answers errors with { "error": "..." }; turn that into a thrown Error.
async function errorFrom(response: Response): Promise<Error> {
  try {
    const body = await response.json();
    if (body?.error) return new Error(body.error);
  } catch {
    // Not JSON: fall through to a generic message.
  }
  return new Error("Something went wrong. Please try again.");
}

// Fetch all messages from the backend
export async function fetchMessages() {
  const response = await fetch(`${API_URL}/api/messages`);
  if (!response.ok) throw await errorFrom(response);
  return response.json();
}

// Send a message; the backend asks Gemini and saves both the message and the reply.
export async function sendMessage(userInput: string) {
  const response = await fetch(`${API_URL}/api/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: userInput }),
  });
  if (!response.ok) throw await errorFrom(response);
  return response.json();
}

// Delete every message
export async function clearChat() {
  const response = await fetch(`${API_URL}/api/messages`, { method: "DELETE" });
  if (!response.ok) throw await errorFrom(response);
}
