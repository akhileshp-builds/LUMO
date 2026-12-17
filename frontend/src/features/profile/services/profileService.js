import { API_ROUTES } from "../../../constants/apiRoutes";
import { apiClient } from "../../../services/apiClient";

export const profileService = {
  async getProfile() {
    const response = await apiClient.get(API_ROUTES.PROFILE);
    return response.data;
  },

  async updateProfile({ full_name }) {
    const response = await apiClient.patch(API_ROUTES.PROFILE, { full_name });
    return response.data;
  },

  async getUsageSummary({ period = "30d" } = {}) {
    const response = await apiClient.get(API_ROUTES.USAGE, {
      params: { period },
    });
    return response.data;
  },
};
