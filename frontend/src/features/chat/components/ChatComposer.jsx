import { useRef, useState } from "react";
import { ArrowUp, Square } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { Spinner } from "../../../components/ui/Spinner";

export function ChatComposer({
  onSend,
  onStop,
  isSending = false,
  isStreaming = false,
  centered = false,
  placeholder = "Message Lumo...",
}) {
  const [value, setValue] = useState("");
  const textareaRef = useRef(null);

  const isBusy = isSending || isStreaming;

  const adjustHeight = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 180)}px`;
  };

  const handleSubmit = (event) => {
    event?.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || isBusy) return;
    onSend?.(trimmed);
    setValue("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSubmit();
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className={`w-full ${centered ? "mx-auto max-w-2xl" : "mx-auto max-w-3xl"}`}
    >
      <div className="rounded-2xl border border-border-strong bg-bg-elevated p-2.5 shadow-card transition-colors focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/15">
        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={(event) => {
            setValue(event.target.value);
            adjustHeight();
          }}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          aria-label="Message input"
          disabled={isSending}
          className="lumo-scrollbar max-h-44 w-full resize-none bg-transparent px-2 py-1.5 text-sm text-text-primary placeholder:text-text-muted focus:outline-none disabled:opacity-60"
        />

        <div className="mt-1.5 flex items-center justify-between gap-2 px-1">
          <span className="text-[11px] text-text-muted">
            Enter to send · Shift+Enter for new line
          </span>

          {isStreaming ? (
            <Button
              variant="secondary"
              size="sm"
              onClick={onStop}
              aria-label="Stop generating"
              className="rounded-xl"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
              <span>Stop</span>
            </Button>
          ) : (
            <Button
              type="submit"
              size="icon"
              disabled={!value.trim() || isBusy}
              aria-label="Send message"
              className="h-8 w-8 rounded-xl"
            >
              {isSending ? (
                <Spinner size={15} className="text-accent-foreground" />
              ) : (
                <ArrowUp className="h-4 w-4" />
              )}
            </Button>
          )}
        </div>
      </div>
    </form>
  );
}
