import { useCallback, useEffect, useRef, useState } from "react";
import { messageService } from "../services/messageService";

export function useChat(conversationId, { onTouchConversation } = {}) {
  const [messages, setMessages] = useState([]);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState("");
  const [failedPrompt, setFailedPrompt] = useState("");

  const [isAtBottom, setIsAtBottom] = useState(true);
  const scrollContainerRef = useRef(null);
  const abortControllerRef = useRef(null);

  const scrollToBottom = useCallback((behavior = "smooth") => {
    const container = scrollContainerRef.current;
    if (!container) return;
    if (typeof container.scrollTo === "function") {
      container.scrollTo({ top: container.scrollHeight, behavior });
    } else {
      container.scrollTop = container.scrollHeight;
    }
    setIsAtBottom(true);
  }, []);

  const handleScroll = useCallback(() => {
    const container = scrollContainerRef.current;
    if (!container) return;
    const distanceFromBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight;
    setIsAtBottom(distanceFromBottom <= 80);
  }, []);

  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsSending(false);
    setIsStreaming(false);
    setMessages((prev) =>
      prev.map((msg) => (msg.status === "streaming" ? { ...msg, status: "cancelled" } : msg))
    );
  }, []);

  useEffect(() => {
    stopStreaming();
    setError("");
    setFailedPrompt("");

    if (!conversationId) {
      setMessages([]);
      return undefined;
    }

    let cancelled = false;
    setIsLoadingMessages(true);

    messageService
      .listMessages(conversationId)
      .then((loaded) => {
        if (!cancelled && !abortControllerRef.current) {
          setMessages((prev) => (prev.length === 0 ? loaded : prev));
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || "Unable to load conversation messages.");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoadingMessages(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [conversationId, stopStreaming]);

  useEffect(() => {
    if (isAtBottom) {
      scrollToBottom("auto");
    }
  }, [messages, isStreaming, isAtBottom, scrollToBottom]);

  useEffect(() => () => stopStreaming(), [stopStreaming]);

  const executeStream = useCallback(
    async ({ streamFn, optimisticUserId = null, promptForRetry = "" }) => {
      const controller = new AbortController();
      abortControllerRef.current = controller;

      const tempAssistantId = `temp-assistant-${Date.now()}`;
      setIsStreaming(true);

      setMessages((prev) => [
        ...prev,
        {
          id: tempAssistantId,
          role: "assistant",
          content: "",
          status: "streaming",
          createdAt: new Date().toISOString(),
        },
      ]);

      try {
        await streamFn({
          signal: controller.signal,
          onStart: ({ assistant_message_id, conversation_title, model, userMessage }) => {
            setIsSending(false);
            if (conversation_title && conversationId) {
              onTouchConversation?.(conversationId, conversation_title);
            }
            setMessages((prev) =>
              prev.map((msg) => {
                if (optimisticUserId && msg.id === optimisticUserId && userMessage) {
                  return userMessage;
                }
                if (msg.id === tempAssistantId) {
                  return {
                    ...msg,
                    id: assistant_message_id || msg.id,
                    model: model || msg.model,
                  };
                }
                return msg;
              })
            );
          },
          onDelta: ({ delta }) => {
            setIsSending(false);
            if (!delta) return;
            setMessages((prev) =>
              prev.map((msg) =>
                msg.status === "streaming" && msg.role === "assistant"
                  ? { ...msg, content: `${msg.content}${delta}` }
                  : msg
              )
            );
          },
          onComplete: ({ assistant_message_id, assistantMessage }) => {
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistant_message_id ||
                msg.id === tempAssistantId ||
                (msg.status === "streaming" && msg.role === "assistant")
                  ? assistantMessage || { ...msg, status: "completed" }
                  : msg
              )
            );
          },
          onError: (errPayload) => {
            const msgText = errPayload?.message || "Failed to generate response.";
            setError(msgText);
            setFailedPrompt(promptForRetry);
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === errPayload?.assistant_message_id ||
                msg.id === tempAssistantId ||
                (msg.status === "streaming" && msg.role === "assistant")
                  ? { ...msg, status: "failed" }
                  : msg
              )
            );
          },
        });
      } catch (err) {
        if (err.name === "AbortError") {
          setMessages((prev) =>
            prev.map((msg) =>
              msg.status === "streaming" && msg.role === "assistant"
                ? { ...msg, status: "cancelled" }
                : msg
            )
          );
        } else {
          setError(err.message || "Unable to complete message stream.");
          setFailedPrompt(promptForRetry);
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === tempAssistantId || (msg.status === "streaming" && msg.role === "assistant")
                ? { ...msg, status: "failed" }
                : msg
            )
          );
        }
      } finally {
        abortControllerRef.current = null;
        setIsSending(false);
        setIsStreaming(false);
      }
    },
    [conversationId, onTouchConversation]
  );

  const sendMessage = useCallback(
    async (rawContent, { overrideConversationId } = {}) => {
      const content = rawContent.trim();
      const targetId = overrideConversationId || conversationId;
      if (!content || !targetId || isStreaming || isSending) return;

      setError("");
      setFailedPrompt("");
      setIsSending(true);
      setIsAtBottom(true);

      const optimisticUserId = `temp-user-${Date.now()}`;
      const userMessage = {
        id: optimisticUserId,
        role: "user",
        content,
        status: "completed",
        createdAt: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, userMessage]);

      const previewTitle = content.length > 60 ? `${content.slice(0, 60)}...` : content;
      onTouchConversation?.(targetId, previewTitle);

      await executeStream({
        optimisticUserId,
        promptForRetry: content,
        streamFn: (callbacks) => messageService.streamMessage(targetId, { content, ...callbacks }),
      });
    },
    [conversationId, executeStream, isSending, isStreaming, onTouchConversation]
  );

  const editMessage = useCallback(
    async (messageId, nextContent) => {
      const trimmed = nextContent.trim();
      if (!trimmed || !conversationId || isStreaming || isSending) return;

      const idx = messages.findIndex((m) => m.id === messageId && m.role === "user");
      if (idx === -1) return;

      setError("");
      setFailedPrompt("");
      setIsSending(true);

      const updatedUserMsg = {
        ...messages[idx],
        content: trimmed,
        updatedAt: new Date().toISOString(),
      };
      setMessages([...messages.slice(0, idx), updatedUserMsg]);

      await executeStream({
        promptForRetry: trimmed,
        streamFn: (callbacks) =>
          messageService.streamEditAndResend(conversationId, messageId, {
            content: trimmed,
            ...callbacks,
          }),
      });
    },
    [conversationId, executeStream, isSending, isStreaming, messages]
  );

  const regenerateResponse = useCallback(
    async (assistantMessageId = null) => {
      if (!conversationId || isStreaming || isSending) return;

      let cutIndex = messages.length;
      let targetUserPrompt = "";

      if (assistantMessageId) {
        const assistantIdx = messages.findIndex((m) => m.id === assistantMessageId);
        if (assistantIdx > 0) {
          for (let i = assistantIdx - 1; i >= 0; i -= 1) {
            if (messages[i].role === "user") {
              targetUserPrompt = messages[i].content;
              cutIndex = i + 1;
              break;
            }
          }
        }
      } else {
        for (let i = messages.length - 1; i >= 0; i -= 1) {
          if (messages[i].role === "user") {
            targetUserPrompt = messages[i].content;
            cutIndex = i + 1;
            break;
          }
        }
      }

      if (!targetUserPrompt) return;

      setError("");
      setFailedPrompt("");
      setIsSending(true);
      setMessages((prev) => prev.slice(0, cutIndex));

      await executeStream({
        promptForRetry: targetUserPrompt,
        streamFn: (callbacks) =>
          messageService.streamRegenerate(conversationId, {
            assistantMessageId,
            ...callbacks,
          }),
      });
    },
    [conversationId, executeStream, isSending, isStreaming, messages]
  );

  const retryFailedMessage = useCallback(async () => {
    const lastFailed = [...messages]
      .reverse()
      .find((m) => m.role === "assistant" && m.status === "failed");
    if (lastFailed) {
      await regenerateResponse(lastFailed.id);
      return;
    }
    if (failedPrompt) {
      await regenerateResponse();
    }
  }, [failedPrompt, messages, regenerateResponse]);

  const clearError = useCallback(() => {
    setError("");
    setFailedPrompt("");
  }, []);

  return {
    messages,
    isNewConversation: !conversationId,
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
  };
}
