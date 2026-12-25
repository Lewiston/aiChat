import { useState } from "react";
import type { FormEvent } from "react";
import { sendMessage, clearChat } from "../../api/api";
import "./InputForm.css";
import { IoSend } from "react-icons/io5";

const InputForm = ({ toggleButton }: { toggleButton: () => void }) => {
  // State management for input form
  const [userInput, setUserInput] = useState("");
  const [sending, setSending] = useState(false);
  // Shown above the form, e.g. when the daily limit is reached
  const [error, setError] = useState("");

  // Run a backend call, show its error if it fails, then refresh the chat
  async function run(action: () => Promise<unknown>) {
    setError("");
    setSending(true);
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setSending(false);
      toggleButton(); // Tells the chat display to fetch messages again
    }
  }

  function handleSend(event: FormEvent) {
    event.preventDefault(); // Prevent a reload after sending
    const text = userInput.trim();
    if (!text || sending) return;
    setUserInput(""); // Clear input field after sending
    run(() => sendMessage(text));
  }

  return (
    <div>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <form className="user-input-form" onSubmit={handleSend}>
        <input
          type="text"
          placeholder="How can I help today?"
          aria-label="Message"
          className="user-input-msg"
          maxLength={2000}
          value={userInput}
          onChange={(event) => setUserInput(event.target.value)}
        />
        <button type="submit" disabled={sending}>
          {sending ? "Sending…" : "Send"}
          <IoSend className="send-icon" />
        </button>
        <button
          type="button"
          className="clear"
          disabled={sending}
          onClick={() => run(clearChat)}
        >
          Clear Chat
        </button>
      </form>
    </div>
  );
};

export default InputForm;
