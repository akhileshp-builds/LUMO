import { API_ROUTES } from "../../../constants/apiRoutes";
import { apiClient } from "../../../services/apiClient";
import { streamSsePost } from "../../../services/sseClient";

export function normalizeMessage(raw) {
  if (!raw) return null;
  return {
    id: raw.id,
    conversationId: raw.conversation_id,
    sequenceNumber: raw.sequence_number,
    role: raw.role,
    content: raw.content || "",
    model: raw.model || null,
    status: raw.status || "completed",
    metadata: raw.metadata || {},
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
  };
}

function dispatchStreamEvents({ onStart, onDelta, onComplete, onError }) {
  return ({ event, data }) => {
    if (event === "message.start") {
      onStart?.({
        ...data,
        userMessage: normalizeMessage(data?.user_message),
      });
    } else if (event === "message.delta") {
      onDelta?.(data);
    } else if (event === "message.completed") {
      onComplete?.({
        ...data,
        assistantMessage: normalizeMessage(data?.assistant_message),
      });
    } else if (event === "error") {
      onError?.(data);
    }
  };
}

export const messageService = {
  async listMessages(conversationId, { page = 1, pageSize = 100 } = {}) {
    const response = await apiClient.get(API_ROUTES.MESSAGES.LIST(conversationId), {
      params: { page, page_size: pageSize },
    });
    const list = Array.isArray(response.data) ? response.data : [];
    return list.map(normalizeMessage);
  },

  async sendMessage(conversationId, { content }) {
    const response = await apiClient.post(API_ROUTES.MESSAGES.LIST(conversationId), { content });
    return {
      userMessage: normalizeMessage(response.data?.user_message),
      assistantMessage: normalizeMessage(response.data?.assistant_message),
      usage: response.data?.usage,
    };
  },

  async streamMessage(conversationId, { content, signal, onStart, onDelta, onComplete, onError }) {
    await streamSsePost({
      path: API_ROUTES.MESSAGES.STREAM(conversationId),
      body: { content },
      signal,
      onEvent: dispatchStreamEvents({ onStart, onDelta, onComplete, onError }),
    });
  },

  async streamRegenerate(
    conversationId,
    { assistantMessageId = null, signal, onStart, onDelta, onComplete, onError }
  ) {
    await streamSsePost({
      path: API_ROUTES.MESSAGES.REGENERATE(conversationId),
      body: assistantMessageId ? { assistant_message_id: assistantMessageId } : {},
      signal,
      onEvent: dispatchStreamEvents({ onStart, onDelta, onComplete, onError }),
    });
  },

  async streamEditAndResend(
    conversationId,
    messageId,
    { content, signal, onStart, onDelta, onComplete, onError }
  ) {
    await streamSsePost({
      path: API_ROUTES.MESSAGES.EDIT(conversationId, messageId),
      body: { content },
      signal,
      onEvent: dispatchStreamEvents({ onStart, onDelta, onComplete, onError }),
    });
  },
};
