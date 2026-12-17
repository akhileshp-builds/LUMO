import { useEffect, useState } from "react";
import { Sliders } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { Card } from "../../../components/ui/Card";
import { Spinner } from "../../../components/ui/Spinner";
import { Textarea } from "../../../components/ui/Textarea";
import { DEFAULT_MODEL_FALLBACK } from "../../../constants/models";

export function ModelSettingsForm({
  settings,
  models = [],
  isLoading = false,
  isSaving = false,
  onSave,
}) {
  const [preferredModel, setPreferredModel] = useState(DEFAULT_MODEL_FALLBACK.id);
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(4096);
  const [streamResponses, setStreamResponses] = useState(true);
  const [systemPrompt, setSystemPrompt] = useState("");

  useEffect(() => {
    if (!settings) return;
    setPreferredModel(settings.preferred_model || DEFAULT_MODEL_FALLBACK.id);
    setTemperature(Number(settings.temperature ?? 0.7));
    setMaxTokens(Number(settings.max_tokens ?? 4096));
    setStreamResponses(settings.stream_responses ?? true);
    setSystemPrompt(settings.system_prompt || "");
  }, [settings]);

  const handleSubmit = (event) => {
    event.preventDefault();
    onSave?.({
      preferred_model: preferredModel,
      temperature: Number(temperature).toFixed(2),
      max_tokens: Number(maxTokens),
      stream_responses: streamResponses,
      system_prompt: systemPrompt,
    });
  };

  return (
    <Card>
      {isLoading ? (
        <div className="flex items-center gap-2 text-sm text-text-secondary">
          <Spinner />
          <span>Loading preferences...</span>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="flex items-center gap-2">
            <Sliders className="h-4 w-4 text-accent" />
            <h2 className="text-base font-semibold text-text-primary">AI & Chat Preferences</h2>
          </div>

          {models.length > 0 ? (
            <div className="space-y-1.5">
              <label
                htmlFor="settings-model"
                className="block text-sm font-medium text-text-primary"
              >
                Preferred model
              </label>
              <select
                id="settings-model"
                value={preferredModel}
                onChange={(event) => setPreferredModel(event.target.value)}
                className="w-full rounded-lg border border-border-strong bg-bg-elevated px-3 py-2 text-sm text-text-primary focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.label} ({m.id})
                  </option>
                ))}
              </select>
            </div>
          ) : null}

          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-sm">
              <label htmlFor="settings-temperature" className="font-medium text-text-primary">
                Temperature
              </label>
              <span className="font-mono text-xs text-text-secondary">{temperature}</span>
            </div>
            <input
              id="settings-temperature"
              type="range"
              min="0"
              max="1"
              step="0.1"
              value={temperature}
              onChange={(event) => setTemperature(Number(event.target.value))}
              className="w-full accent-accent"
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="settings-max-tokens"
              className="block text-sm font-medium text-text-primary"
            >
              Max output tokens
            </label>
            <input
              id="settings-max-tokens"
              type="number"
              min="1"
              max="16384"
              value={maxTokens}
              onChange={(event) => setMaxTokens(Number(event.target.value))}
              className="w-full rounded-lg border border-border-strong bg-bg-elevated px-3 py-2 text-sm text-text-primary focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
            />
          </div>

          <label className="flex items-center justify-between rounded-xl border border-border-subtle bg-bg-primary p-3 text-sm">
            <div>
              <p className="font-medium text-text-primary">Stream responses</p>
              <p className="text-xs text-text-secondary">
                Display assistant tokens incrementally as they are generated.
              </p>
            </div>
            <input
              type="checkbox"
              checked={streamResponses}
              onChange={(event) => setStreamResponses(event.target.checked)}
              aria-label="Stream responses"
              className="h-4 w-4 accent-accent"
            />
          </label>

          <Textarea
            id="settings-system-prompt"
            label="Default system prompt"
            rows={4}
            value={systemPrompt}
            onChange={(event) => setSystemPrompt(event.target.value)}
            placeholder="Optional system instruction applied to new conversations..."
          />

          <div className="flex justify-end">
            <Button type="submit" disabled={isSaving}>
              {isSaving ? "Saving..." : "Save preferences"}
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
}
