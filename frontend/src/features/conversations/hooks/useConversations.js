import { useCallback, useEffect, useState } from "react";
import { conversationService } from "../services/conversationService";

export function useConversations() {
  const [conversations, setConversations] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [error, setError] = useState("");

  const refreshConversations = useCallback(async ({ search = "" } = {}) => {
    setIsLoading(true);
    setError("");
    try {
      const result = await conversationService.listConversations({
        archived: "false",
        search,
        page: 1,
        pageSize: 20,
      });
      setConversations(result.items);
      setPagination(result.pagination);
    } catch (err) {
      setError(err.message || "Failed to load conversations.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshConversations();
  }, [refreshConversations]);

  const loadMore = useCallback(async () => {
    if (!pagination?.next || isLoadingMore) return;
    const nextPage = (pagination.page || 1) + 1;
    setIsLoadingMore(true);
    try {
      const result = await conversationService.listConversations({
        archived: "false",
        page: nextPage,
        pageSize: pagination.page_size || 20,
      });
      setConversations((prev) => {
        const existingIds = new Set(prev.map((c) => c.id));
        const additions = result.items.filter((item) => !existingIds.has(item.id));
        return [...prev, ...additions];
      });
      setPagination(result.pagination);
    } catch (err) {
      setError(err.message || "Failed to load more conversations.");
    } finally {
      setIsLoadingMore(false);
    }
  }, [isLoadingMore, pagination]);

  const createConversation = useCallback(async (title = "New Chat") => {
    const created = await conversationService.createConversation({ title });
    setConversations((prev) => [created, ...prev]);
    return created;
  }, []);

  const renameConversation = useCallback(async (conversationId, nextTitle) => {
    const trimmed = nextTitle.trim();
    if (!trimmed) return null;
    const updated = await conversationService.updateConversation(conversationId, {
      title: trimmed,
    });
    setConversations((prev) => prev.map((conv) => (conv.id === conversationId ? updated : conv)));
    return updated;
  }, []);

  const togglePinConversation = useCallback(
    async (conversationId, currentPinned = null) => {
      const existing = conversations.find((c) => c.id === conversationId);
      const nextPinned = currentPinned !== null ? !currentPinned : !(existing?.isPinned ?? false);
      const updated = await conversationService.updateConversation(conversationId, {
        is_pinned: nextPinned,
      });
      setConversations((prev) => prev.map((conv) => (conv.id === conversationId ? updated : conv)));
      return updated;
    },
    [conversations]
  );

  const toggleArchiveConversation = useCallback(
    async (conversationId, currentArchived = null) => {
      const existing = conversations.find((c) => c.id === conversationId);
      const nextArchived =
        currentArchived !== null ? !currentArchived : !(existing?.isArchived ?? false);
      const updated = await conversationService.updateConversation(conversationId, {
        is_archived: nextArchived,
      });
      setConversations((prev) => {
        if (nextArchived) {
          return prev.filter((conv) => conv.id !== conversationId);
        }
        const exists = prev.some((conv) => conv.id === conversationId);
        return exists
          ? prev.map((conv) => (conv.id === conversationId ? updated : conv))
          : [updated, ...prev];
      });
      return updated;
    },
    [conversations]
  );

  const deleteConversation = useCallback(async (conversationId) => {
    await conversationService.deleteConversation(conversationId);
    setConversations((prev) => prev.filter((conv) => conv.id !== conversationId));
  }, []);

  const touchConversation = useCallback((conversationId, nextTitle = null) => {
    const timestamp = new Date().toISOString();
    setConversations((prev) =>
      prev.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              lastMessageAt: timestamp,
              title: nextTitle || conv.title,
            }
          : conv
      )
    );
  }, []);

  return {
    conversations,
    hasMore: Boolean(pagination?.next),
    isLoading,
    isLoadingMore,
    error,
    refreshConversations,
    loadMore,
    createConversation,
    renameConversation,
    togglePinConversation,
    toggleArchiveConversation,
    deleteConversation,
    touchConversation,
  };
}
