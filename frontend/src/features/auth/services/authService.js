import { API_ROUTES } from "../../../constants/apiRoutes";
import { apiClient, clearCsrfTokenCache, ensureCsrfToken } from "../../../services/apiClient";

export const authService = {
  async initCsrf() {
    return ensureCsrfToken();
  },

  async register({ full_name, email, password, confirm_password }) {
    const response = await apiClient.post(API_ROUTES.AUTH.REGISTER, {
      full_name,
      email,
      password,
      confirm_password,
    });
    return response.data;
  },

  async login({ email, password }) {
    const response = await apiClient.post(API_ROUTES.AUTH.LOGIN, {
      email,
      password,
    });
    return response.data;
  },

  async logout() {
    try {
      const response = await apiClient.post(API_ROUTES.AUTH.LOGOUT);
      return response.data;
    } finally {
      clearCsrfTokenCache();
    }
  },

  async refreshSession() {
    const response = await apiClient.post(API_ROUTES.AUTH.REFRESH);
    return response.data;
  },

  async getCurrentUser(options = {}) {
    const response = await apiClient.get(API_ROUTES.AUTH.ME, options);
    return response.data;
  },

  async requestPasswordReset({ email }) {
    const response = await apiClient.post(API_ROUTES.AUTH.PASSWORD_RESET, { email });
    return response.data;
  },

  async confirmPasswordReset({ uid, token, new_password, confirm_password }) {
    const response = await apiClient.post(API_ROUTES.AUTH.PASSWORD_RESET_CONFIRM, {
      uid,
      token,
      new_password,
      confirm_password,
    });
    return response.data;
  },

  async changePassword({ current_password, new_password, confirm_password }) {
    const response = await apiClient.post(API_ROUTES.AUTH.PASSWORD_CHANGE, {
      current_password,
      new_password,
      confirm_password,
    });
    return response.data;
  },
};
