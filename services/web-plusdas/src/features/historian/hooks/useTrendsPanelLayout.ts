import { useEffect, useRef, useState } from "react";
import { useNotesSidebar } from "@/shared/contexts/NotesSidebarContext";
import { useBreakpoint } from "@/shared/hooks/useBreakpoint";

/** Where the Trends panel is: a column beside the charts on laptops (it gives way to the Notes
 * column, which shares the width), a drawer over the charts below that. */
export function useTrendsPanelLayout() {
  const { isNotesCollapsed, setIsNotesCollapsed } = useNotesSidebar();
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  // Wide = 1.5x the default panel width (20rem → 30rem), for long device and point names.
  const [isSidebarWide, setIsSidebarWide] = useState(false);
  const previousSidebarStateRef = useRef<boolean | null>(null);
  const previousNotesStateRef = useRef<boolean | null>(null);
  // Below laptop width the Trends panel is a drawer over the charts, not a column beside them.
  const isLaptop = useBreakpoint() === "laptop";
  const [isTrendsDrawerOpen, setIsTrendsDrawerOpen] = useState(false);

  // Read by the effect below when the Notes column opens or closes, not a reason to run it.
  const isSidebarOpenRef = useRef(isSidebarOpen);
  useEffect(() => { isSidebarOpenRef.current = isSidebarOpen; });
  useEffect(() => {
    // The Notes column and the Trends panel share the laptop width; smaller layouts use drawers.
    if (!isLaptop) return;
    if (!isNotesCollapsed) {
      if (previousSidebarStateRef.current === null) previousSidebarStateRef.current = isSidebarOpenRef.current;
      setIsSidebarOpen(false);
    } else {
      if (previousSidebarStateRef.current !== null) {
        setIsSidebarOpen(previousSidebarStateRef.current);
        previousSidebarStateRef.current = null;
      }
    }
  }, [isNotesCollapsed, isLaptop]);

  const togglePanel = () => {
    if (!isLaptop) {
      setIsTrendsDrawerOpen(open => !open);
    } else if (!isSidebarOpen && !isNotesCollapsed) {
      if (previousNotesStateRef.current === null) previousNotesStateRef.current = isNotesCollapsed;
      setIsNotesCollapsed(true);
      setIsSidebarOpen(true);
    } else if (isSidebarOpen && previousNotesStateRef.current !== null) {
      setIsNotesCollapsed(previousNotesStateRef.current);
      previousNotesStateRef.current = null;
      setIsSidebarOpen(false);
    } else {
      setIsSidebarOpen(!isSidebarOpen);
    }
  };

  /** Shows the panel (to reveal a point in its tree). */
  const showPanel = () => {
    if (!isLaptop) setIsTrendsDrawerOpen(true);
    else if (!isSidebarOpen) togglePanel();
  };

  return {
    isLaptop,
    isSidebarOpen,
    isSidebarWide,
    toggleSidebarWide: () => setIsSidebarWide(wide => !wide),
    isTrendsDrawerOpen,
    setIsTrendsDrawerOpen,
    togglePanel,
    showPanel,
  };
}
