import { API_ROUTES } from "../../../constants/apiRoutes";
import { apiClient } from "../../../services/apiClient";

export const settingsService = {
  async getSettings() {
    const response = await apiClient.get(API_ROUTES.SETTINGS);
    return response.data;
  },

  async updateSettings(payload) {
    const response = await apiClient.patch(API_ROUTES.SETTINGS, payload);
    return response.data;
  },

  async listModels() {
    const response = await apiClient.get(API_ROUTES.MODELS);
    return response.data;
  },
};
