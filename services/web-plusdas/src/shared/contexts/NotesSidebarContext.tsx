import { useState, useEffect, ReactNode } from "react";
import { NotesSidebarContext } from "@/shared/hooks/useNotesSidebar";

const NOTES_PANEL_STORAGE_KEY = "notes_panel_collapsed";

export function NotesSidebarProvider({ children }: { children: ReactNode }) {
  const [isNotesCollapsed, setIsNotesCollapsed] = useState(() => {
    const saved = localStorage.getItem(NOTES_PANEL_STORAGE_KEY);
    return saved ? JSON.parse(saved) : false;
  });

  useEffect(() => {
    localStorage.setItem(NOTES_PANEL_STORAGE_KEY, JSON.stringify(isNotesCollapsed));
  }, [isNotesCollapsed]);

  return (
    <NotesSidebarContext.Provider value={{ isNotesCollapsed, setIsNotesCollapsed }}>
      {children}
    </NotesSidebarContext.Provider>
  );
}
