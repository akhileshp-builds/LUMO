import { Monitor, Moon, Sun } from "lucide-react";
import { Card } from "../../../components/ui/Card";

export function AppearanceSettings({ theme, onSelectTheme, isSaving = false }) {
  const options = [
    { id: "light", label: "Light", icon: Sun },
    { id: "dark", label: "Dark", icon: Moon },
    { id: "system", label: "System", icon: Monitor },
  ];

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-base font-semibold text-text-primary">Theme Preference</h2>
        <p className="text-xs text-text-secondary">
          Select Light, Dark, or follow your operating system preference.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        {options.map((option) => {
          const Icon = option.icon;
          const active = theme === option.id;
          return (
            <button
              key={option.id}
              type="button"
              disabled={isSaving}
              onClick={() => onSelectTheme(option.id)}
              aria-pressed={active}
              className={`flex items-center justify-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium transition-colors ${
                active
                  ? "border-accent bg-accent-soft text-accent dark:text-blue-200"
                  : "border-border-subtle bg-bg-primary text-text-secondary hover:bg-bg-secondary hover:text-text-primary"
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{option.label}</span>
            </button>
          );
        })}
      </div>
    </Card>
  );
}
