import { createContext, useCallback, useEffect, useState } from "react";
import { authService } from "../features/auth/services/authService";
import { setSessionExpiredHandler } from "../services/apiClient";

// eslint-disable-next-line react-refresh/only-export-components
export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionExpired, setSessionExpired] = useState(false);

  const handleSessionExpired = useCallback(() => {
    setUser((prevUser) => {
      if (prevUser) {
        setSessionExpired(true);
      }
      return null;
    });
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(handleSessionExpired);
    return () => setSessionExpiredHandler(null);
  }, [handleSessionExpired]);

  const bootstrapAuth = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await authService.getCurrentUser({ _skipSessionExpiredNotice: true });
      setUser(data?.user || null);
      setSessionExpired(false);
    } catch {
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    bootstrapAuth();
  }, [bootstrapAuth]);

  const login = useCallback(async (credentials) => {
    const data = await authService.login(credentials);
    setUser(data.user);
    setSessionExpired(false);
    return data.user;
  }, []);

  const register = useCallback(async (payload) => {
    const data = await authService.register(payload);
    setUser(data.user);
    setSessionExpired(false);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } finally {
      setUser(null);
      setSessionExpired(false);
    }
  }, []);

  const clearSessionExpired = useCallback(() => {
    setSessionExpired(false);
  }, []);

  const updateUser = useCallback((nextUser) => {
    setUser(nextUser);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        sessionExpired,
        login,
        register,
        logout,
        updateUser,
        refreshUser: bootstrapAuth,
        clearSessionExpired,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
