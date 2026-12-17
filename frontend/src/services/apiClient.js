import axios from "axios";
import { API_ROUTES } from "../constants/apiRoutes";
import { getErrorMessage } from "../constants/errorCodes";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const UNSAFE_METHODS = new Set(["post", "put", "patch", "delete"]);
const AUTH_SKIP_REFRESH_PATHS = [
  API_ROUTES.AUTH.LOGIN,
  API_ROUTES.AUTH.REGISTER,
  API_ROUTES.AUTH.REFRESH,
  API_ROUTES.AUTH.LOGOUT,
  API_ROUTES.AUTH.PASSWORD_RESET,
  API_ROUTES.AUTH.PASSWORD_RESET_CONFIRM,
  API_ROUTES.AUTH.CSRF,
];

let memoryCsrfToken = null;
let sessionExpiredHandler = null;
let activeRefreshPromise = null;

export class ApiError extends Error {
  constructor({ code, message, status = 0, details = {}, requestId = null }) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
    this.requestId = requestId;
  }
}

export function setSessionExpiredHandler(handler) {
  sessionExpiredHandler = handler;
}

export function clearCsrfTokenCache() {
  memoryCsrfToken = null;
}

function readCookie(name) {
  if (typeof document === "undefined") return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export async function ensureCsrfToken() {
  const cookieToken = readCookie("csrftoken");
  if (cookieToken) {
    memoryCsrfToken = cookieToken;
    return cookieToken;
  }
  if (memoryCsrfToken) {
    return memoryCsrfToken;
  }

  const response = await axios.get(`${baseURL}${API_ROUTES.AUTH.CSRF}`, {
    withCredentials: true,
  });
  const token = response.data?.data?.csrf_token || readCookie("csrftoken") || null;
  memoryCsrfToken = token;
  return token;
}

/**
 * Single-flight refresh helper shared by Axios REST and fetch SSE clients.
 */
export async function refreshAuthSession({ skipExpiredNotice = false } = {}) {
  if (!activeRefreshPromise) {
    activeRefreshPromise = (async () => {
      const csrfToken = await ensureCsrfToken();
      await axios.post(
        `${baseURL}${API_ROUTES.AUTH.REFRESH}`,
        {},
        {
          withCredentials: true,
          headers: csrfToken ? { "X-CSRFToken": csrfToken } : {},
        }
      );
    })().finally(() => {
      activeRefreshPromise = null;
    });
  }

  try {
    await activeRefreshPromise;
  } catch (err) {
    if (sessionExpiredHandler && !skipExpiredNotice) {
      sessionExpiredHandler();
    }
    throw toApiError(err);
  }
}

function shouldAttemptRefresh(config) {
  if (!config || config._retry) return false;
  const url = config.url || "";
  return !AUTH_SKIP_REFRESH_PATHS.some((path) => url.includes(path));
}

export const apiClient = axios.create({
  baseURL,
  timeout: 15000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(async (config) => {
  const method = (config.method || "get").toLowerCase();
  if (UNSAFE_METHODS.has(method)) {
    const csrfToken = await ensureCsrfToken();
    if (csrfToken) {
      config.headers["X-CSRFToken"] = csrfToken;
    }
  }
  return config;
});

function toApiError(error) {
  if (error instanceof ApiError) {
    return error;
  }
  if (!error?.response) {
    return new ApiError({
      code: "NETWORK_ERROR",
      message: getErrorMessage("NETWORK_ERROR"),
      status: 0,
    });
  }

  const { status, data } = error.response;
  const apiErrorPayload = data?.error || {};
  const code = apiErrorPayload.code || "INTERNAL_SERVER_ERROR";
  const message = apiErrorPayload.message || getErrorMessage(code);

  return new ApiError({
    code,
    message,
    status,
    details: apiErrorPayload.details || {},
    requestId: apiErrorPayload.request_id || null,
  });
}

apiClient.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    const originalConfig = error.config;
    const status = error.response?.status;

    if (status === 401 && shouldAttemptRefresh(originalConfig)) {
      originalConfig._retry = true;
      await refreshAuthSession({
        skipExpiredNotice: Boolean(originalConfig._skipSessionExpiredNotice),
      });
      return apiClient(originalConfig);
    }

    return Promise.reject(toApiError(error));
  }
);
