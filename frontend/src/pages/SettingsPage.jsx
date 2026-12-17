import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";
import { AccountActionsCard } from "../features/settings/components/AccountActionsCard";
import { AppearanceSettings } from "../features/settings/components/AppearanceSettings";
import { ChangePasswordForm } from "../features/settings/components/ChangePasswordForm";
import { ModelSettingsForm } from "../features/settings/components/ModelSettingsForm";
import { settingsService } from "../features/settings/services/settingsService";

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const { data: serverSettings, isLoading } = useQuery({
    queryKey: ["user-settings"],
    queryFn: settingsService.getSettings,
    retry: false,
  });

  const { data: models = [] } = useQuery({
    queryKey: ["ai-models"],
    queryFn: settingsService.listModels,
    retry: false,
  });

  const mutation = useMutation({
    mutationFn: (payload) => settingsService.updateSettings(payload),
    onSuccess: (updated) => {
      queryClient.setQueryData(["user-settings"], updated);
      addToast({ title: "Settings saved", variant: "success" });
    },
    onError: (err) => {
      addToast({
        title: "Failed to save settings",
        description: err.message,
        variant: "error",
      });
    },
  });

  const handleSelectTheme = (nextTheme) => {
    setTheme(nextTheme);
    mutation.mutate({ theme: nextTheme });
  };

  const handleSaveModelPreferences = (payload) => {
    mutation.mutate({ ...payload, theme });
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Settings</h1>
        <p className="mt-1 text-sm text-text-secondary">
          Manage theme, AI preferences, password security, and account details.
        </p>
      </div>

      <AppearanceSettings
        theme={theme}
        onSelectTheme={handleSelectTheme}
        isSaving={mutation.isPending}
      />

      <ModelSettingsForm
        settings={serverSettings}
        models={models}
        isLoading={isLoading}
        isSaving={mutation.isPending}
        onSave={handleSaveModelPreferences}
      />

      <ChangePasswordForm />

      <AccountActionsCard />
    </div>
  );
}
