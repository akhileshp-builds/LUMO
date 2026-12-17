import { useEffect, useRef, useState } from "react";
import { MessageSquare } from "lucide-react";
import { useLocation, useNavigate, useOutletContext, useParams } from "react-router-dom";
import { EmptyState } from "../../../components/feedback/EmptyState";
import { Button } from "../../../components/ui/Button";
import { Skeleton } from "../../../components/ui/Skeleton";
import { useToast } from "../../../context/ToastContext";
import { conversationService } from "../../conversations/services/conversationService";
import { useChat } from "../hooks/useChat";
import { ChatComposer } from "./ChatComposer";
import { MessageList } from "./MessageList";

export function ChatWindow() {
  const { conversationId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const { conversationsApi } = useOutletContext();

  const cachedConversation = conversationsApi.conversations.find(
    (conv) => conv.id === conversationId
  );
  const [fetchedConversation, setFetchedConversation] = useState(null);
  const [isCheckingConversation, setIsCheckingConversation] = useState(false);

  const conversation =
    cachedConversation || (fetchedConversation?.id === conversationId ? fetchedConversation : null);

  useEffect(() => {
    if (!conversationId || cachedConversation) {
      setFetchedConversation(null);
      setIsCheckingConversation(false);
      return undefined;
    }

    let cancelled = false;
    setIsCheckingConversation(true);
    conversationService
      .getConversation(conversationId)
      .then((conv) => {
        if (!cancelled) {
          setFetchedConversation(conv);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setFetchedConversation(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsCheckingConversation(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [cachedConversation, conversationId]);

  const {
    messages,
    isLoadingMessages,
    isSending,
    isStreaming,
    error,
    scrollContainerRef,
    isAtBottom,
    handleScroll,
    scrollToBottom,
    sendMessage,
    stopStreaming,
    editMessage,
    regenerateResponse,
    retryFailedMessage,
    clearError,
  } = useChat(conversationId, {
    onTouchConversation: conversationsApi.touchConversation,
  });

  const consumedPromptRef = useRef(null);

  useEffect(() => {
    const initialPrompt = location.state?.initialPrompt;
    if (!initialPrompt || !conversationId || !conversation) return undefined;

    const key = `${conversationId}:${initialPrompt}`;
    if (consumedPromptRef.current === key) return undefined;

    // Defer past React StrictMode's simulated unmount so its cleanup does not abort the initial stream.
    const timer = window.setTimeout(() => {
      if (consumedPromptRef.current === key) return;
      consumedPromptRef.current = key;
      navigate(location.pathname, { replace: true, state: null });
      sendMessage(initialPrompt);
    }, 0);

    return () => {
      window.clearTimeout(timer);
    };
  }, [conversation, conversationId, location.pathname, location.state, navigate, sendMessage]);

  if ((isCheckingConversation || conversationsApi.isLoading) && !conversation) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-6 px-4 py-8 sm:px-6">
        <Skeleton className="ml-auto h-12 w-2/3" />
        <Skeleton className="h-24 w-4/5" />
      </div>
    );
  }

  if (!conversation) {
    return (
      <div className="mx-auto flex h-full max-w-lg flex-col items-center justify-center gap-4 px-4 py-12">
        <EmptyState
          icon={MessageSquare}
          title="Conversation not found"
          description="This thread may have been deleted or is unavailable."
        />
        <Button onClick={() => navigate("/")}>Start a New Chat</Button>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <MessageList
        messages={messages}
        isLoading={isLoadingMessages}
        isSending={isSending}
        isStreaming={isStreaming}
        error={error}
        scrollContainerRef={scrollContainerRef}
        isAtBottom={isAtBottom}
        onScroll={handleScroll}
        onScrollToBottom={scrollToBottom}
        onEditUserMessage={(messageId, nextContent) => {
          editMessage(messageId, nextContent);
          addToast({ title: "Message updated and resent", variant: "info" });
        }}
        onRegenerate={(assistantMessageId) => {
          regenerateResponse(assistantMessageId);
          addToast({ title: "Regenerating response", variant: "info" });
        }}
        onRetryError={retryFailedMessage}
        onDismissError={clearError}
      />

      <div className="border-t border-border-subtle bg-bg-primary/95 px-4 py-3 backdrop-blur-sm sm:px-6">
        <ChatComposer
          isSending={isSending}
          isStreaming={isStreaming}
          onStop={stopStreaming}
          onSend={(content) => sendMessage(content)}
        />
      </div>
    </div>
  );
}
