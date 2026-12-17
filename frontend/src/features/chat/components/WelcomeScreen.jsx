import { useState } from "react";
import { Sparkles } from "lucide-react";
import { useNavigate, useOutletContext } from "react-router-dom";
import { Badge } from "../../../components/ui/Badge";
import { useToast } from "../../../context/ToastContext";
import { useAuth } from "../../auth/hooks/useAuth";
import { SUGGESTED_PROMPTS } from "../constants/suggestedPrompts";
import { ChatComposer } from "./ChatComposer";

export function WelcomeScreen() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const { conversationsApi } = useOutletContext();
  const [isCreating, setIsCreating] = useState(false);

  const firstName = user?.full_name?.trim().split(/\s+/)[0] || "there";

  const handleStartPrompt = async (promptText) => {
    const trimmed = promptText.trim();
    if (!trimmed || isCreating) return;

    setIsCreating(true);
    try {
      const created = await conversationsApi.createConversation("New Chat");
      navigate(`/chat/${created.id}`, {
        state: {
          initialPrompt: trimmed,
        },
      });
    } catch (error) {
      addToast({
        title: "Unable to start conversation",
        description: error.message || "Please try again.",
        variant: "error",
      });
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div className="flex min-h-full flex-col items-center justify-center px-4 py-10 sm:px-6">
      <div className="w-full max-w-3xl space-y-8">
        <div className="space-y-3 text-center">
          <Badge variant="accent" className="mx-auto">
            <Sparkles className="h-3.5 w-3.5" />
            <span>Powered by Gemini &amp; Claude</span>
          </Badge>

          <h1 className="text-display-sm font-bold text-text-primary sm:text-display-md">
            Hello, {firstName}. What can we build today?
          </h1>

          <p className="mx-auto max-w-xl text-sm text-text-secondary sm:text-base">
            Lumo is your fast, structured AI chat workspace for engineering, writing, and
            architecture exploration.
          </p>
        </div>

        <ChatComposer
          centered
          isSending={isCreating}
          onSend={handleStartPrompt}
          placeholder="Ask anything or pick a suggested prompt below..."
        />

        <div className="mx-auto grid max-w-2xl gap-3 sm:grid-cols-2">
          {SUGGESTED_PROMPTS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                disabled={isCreating}
                onClick={() => handleStartPrompt(item.prompt)}
                className="group flex items-start gap-3 rounded-2xl border border-border-subtle bg-bg-elevated p-4 text-left shadow-soft transition-all hover:border-accent/40 hover:shadow-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-60"
              >
                <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-accent-soft text-accent transition-transform group-hover:scale-105 dark:text-blue-200">
                  <Icon className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <h2 className="text-sm font-semibold text-text-primary">{item.title}</h2>
                  <p className="mt-1 text-xs leading-relaxed text-text-secondary">
                    {item.description}
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
