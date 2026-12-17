import { API_ROUTES } from "../../../constants/apiRoutes";
import { apiClient } from "../../../services/apiClient";

export function normalizeConversation(raw) {
  if (!raw) return null;
  return {
    id: raw.id,
    title: raw.title,
    model: raw.model,
    systemPromptOverride: raw.system_prompt_override ?? null,
    isArchived: Boolean(raw.is_archived),
    isPinned: Boolean(raw.is_pinned),
    lastMessageAt: raw.last_message_at || raw.created_at,
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
  };
}

export const conversationService = {
  async listConversations({ search = "", archived = "false", page = 1, pageSize = 20 } = {}) {
    const response = await apiClient.get(API_ROUTES.CONVERSATIONS.LIST, {
      params: {
        search: search || undefined,
        archived,
        page,
        page_size: pageSize,
      },
    });
    const list = Array.isArray(response.data) ? response.data : [];
    return {
      items: list.map(normalizeConversation),
      pagination: response.meta?.pagination || null,
    };
  },

  async getConversation(conversationId) {
    const response = await apiClient.get(API_ROUTES.CONVERSATIONS.DETAIL(conversationId));
    return normalizeConversation(response.data);
  },

  async createConversation(payload = {}) {
    const response = await apiClient.post(API_ROUTES.CONVERSATIONS.LIST, payload);
    return normalizeConversation(response.data);
  },

  async updateConversation(conversationId, payload) {
    const response = await apiClient.patch(
      API_ROUTES.CONVERSATIONS.DETAIL(conversationId),
      payload
    );
    return normalizeConversation(response.data);
  },

  async deleteConversation(conversationId) {
    const response = await apiClient.delete(API_ROUTES.CONVERSATIONS.DETAIL(conversationId));
    return response.data;
  },
};
