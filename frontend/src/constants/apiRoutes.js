export const API_ROUTES = {
  HEALTH: "/health/",
  AUTH: {
    CSRF: "/auth/csrf/",
    REGISTER: "/auth/register/",
    LOGIN: "/auth/login/",
    REFRESH: "/auth/refresh/",
    LOGOUT: "/auth/logout/",
    ME: "/auth/me/",
    PASSWORD_RESET: "/auth/password-reset/",
    PASSWORD_RESET_CONFIRM: "/auth/password-reset/confirm/",
    PASSWORD_CHANGE: "/auth/password/change/",
  },
  PROFILE: "/users/me/",
  CONVERSATIONS: {
    LIST: "/conversations/",
    DETAIL: (id) => `/conversations/${id}/`,
  },
  MESSAGES: {
    LIST: (conversationId) => `/conversations/${conversationId}/messages/`,
    STREAM: (conversationId) => `/conversations/${conversationId}/messages/stream/`,
    REGENERATE: (conversationId) => `/conversations/${conversationId}/messages/regenerate/`,
    EDIT: (conversationId, messageId) =>
      `/conversations/${conversationId}/messages/${messageId}/edit/`,
  },
  SETTINGS: "/settings/",
  USAGE: "/usage/summary/",
  MODELS: "/models/",
};
