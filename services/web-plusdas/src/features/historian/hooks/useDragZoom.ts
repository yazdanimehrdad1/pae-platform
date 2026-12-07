import { useState, type MouseEvent, type RefObject } from "react";

// Smallest drag that zooms: a shorter one is taken as a click.
const MIN_ZOOM_MS = 60_000;

/** Drag across a chart to zoom to that time span. `timestampAt` maps a pixel in the container to
 * a time (read at event time, so it can follow the chart's current layout). */
export function useDragZoom({ containerRef, timestampAt, onZoom }: {
  containerRef: RefObject<HTMLDivElement>;
  timestampAt: (x: number, containerWidth: number) => number;
  onZoom: (range: { start: number; end: number }) => void;
}) {
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState<{ x: number; timestamp: number } | null>(null);
  const [dragEnd, setDragEnd] = useState<{ x: number; timestamp: number } | null>(null);

  const onMouseDown = (event: MouseEvent<HTMLDivElement>) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = event.clientX - rect.left;
    setIsDragging(true);
    setDragStart({ x, timestamp: timestampAt(x, rect.width) });
    setDragEnd(null);
  };

  const onMouseMove = (event: MouseEvent<HTMLDivElement>) => {
    if (!isDragging || !dragStart || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = event.clientX - rect.left;
    setDragEnd({ x, timestamp: timestampAt(x, rect.width) });
  };

  const onMouseUp = () => {
    if (!isDragging || !dragStart) return;
    if (dragEnd) {
      const start = Math.min(dragStart.timestamp, dragEnd.timestamp);
      const end = Math.max(dragStart.timestamp, dragEnd.timestamp);
      if (Math.abs(end - start) > MIN_ZOOM_MS) onZoom({ start, end });
    }
    setIsDragging(false);
    setDragStart(null);
    setDragEnd(null);
  };

  // The highlighted span while dragging, in container pixels.
  const selectionRect = isDragging && dragStart && dragEnd && containerRef.current
    ? { left: Math.min(dragStart.x, dragEnd.x), width: Math.abs(dragEnd.x - dragStart.x), top: 0, height: containerRef.current.getBoundingClientRect().height }
    : null;

  return { handlers: { onMouseDown, onMouseMove, onMouseUp, onMouseLeave: onMouseUp }, selectionRect };
}
