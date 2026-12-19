import { createContext, useContext, useState } from "react";
import type { AssetDefaults, SiteConfig } from "@/api/types/powerflow";
import type { EditorSelection } from "../lib/editorSelection";
import { getAt, hasDraftChanges, pathKey, setAt, type DraftPath } from "../lib/siteDraft";
import { NO_FIELD_ERRORS, type SiteFieldErrors } from "../lib/validationErrors";

/** The site editor's draft of a whole stored site. A newer `config` (a refetch) replaces it only
 * while nothing is unsaved, so a refetch never wipes the user's edits. */
export function useSiteDraft(config: SiteConfig) {
  const [draft, setDraft] = useState<SiteConfig>(config);
  const [base, setBase] = useState(config);
  if (config !== base) {
    // Adjusting state while rendering: React re-renders at once with the synced values.
    setBase(config);
    if (!hasDraftChanges(base, draft)) setDraft(config);
  }
  return {
    draft,
    setDraft,
    reset: () => setDraft(config),
    dirty: hasDraftChanges(config, draft),
  };
}

export interface SiteEditorContextValue {
  draft: SiteConfig;
  // The site as stored: items it has keep their ids (point names and Modbus depend on them).
  stored: SiteConfig;
  setDraft: (update: (draft: SiteConfig) => SiteConfig) => void;
  errors: SiteFieldErrors;
  loadScenarios: string[];
  pvScenarios: string[];
  // powerflow's starting values for new items (undefined while loading or if it failed).
  defaults: AssetDefaults | undefined;
  // The element the panel edits (picked on the diagram or the toolbar); null: none.
  selection: EditorSelection | null;
  select: (selection: EditorSelection | null) => void;
}

export const SiteEditorContext = createContext<SiteEditorContextValue | null>(null);

export function useSiteEditor() {
  const context = useContext(SiteEditorContext);
  if (!context) throw new Error("useSiteEditor must be used inside the site editor");
  return context;
}

/** One field of the draft: its value, a setter and its validation messages. */
export function useDraftField(path: DraftPath) {
  const { draft, setDraft, errors } = useSiteEditor();
  return {
    value: getAt(draft, path),
    set: (value: unknown) => setDraft((current) => setAt(current, path, value)),
    errors: errors.byPath.get(pathKey(path)) ?? NO_FIELD_ERRORS.messages,
  };
}
