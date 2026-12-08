import { createContext, useContext } from "react";

// The context lives apart from NotesSidebarContext.tsx so that file exports only a component
// (React Fast Refresh).

export interface NotesSidebarContextType {
  isNotesCollapsed: boolean;
  setIsNotesCollapsed: (collapsed: boolean) => void;
}

export const NotesSidebarContext = createContext<NotesSidebarContextType | undefined>(undefined);

export function useNotesSidebar() {
  const context = useContext(NotesSidebarContext);
  if (context === undefined) {
    throw new Error("useNotesSidebar must be used within a NotesSidebarProvider");
  }
  return context;
}
