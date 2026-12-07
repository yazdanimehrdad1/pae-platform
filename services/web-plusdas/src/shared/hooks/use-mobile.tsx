import * as React from "react"

// The app's three layouts, on Tailwind's default breakpoints: phone below `md` (768px), tablet from
// `md` to below `xl` (1280px, so 1024 landscape is a tablet), laptop from `xl`. Prefer `md:`/`xl:`
// classes; use this only where the DOM itself differs (a drawer instead of an inline panel).
// A phone turned sideways (short and not tablet-wide) is a phone too, so it keeps the full width
// for the page instead of an icon rail. In CSS: the `[@media(max-height:499px)_and_(max-width:1023px)]:` variant.
export type Breakpoint = "phone" | "tablet" | "laptop"

const TABLET_MIN_WIDTH = 768
const LAPTOP_MIN_WIDTH = 1280
const SIDEWAYS_PHONE_QUERY = "(max-height: 499px) and (max-width: 1023px)"

function currentBreakpoint(): Breakpoint {
  // No matchMedia (jsdom, server): the full laptop layout.
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return "laptop"
  if (window.matchMedia(SIDEWAYS_PHONE_QUERY).matches) return "phone"
  if (window.matchMedia(`(min-width: ${LAPTOP_MIN_WIDTH}px)`).matches) return "laptop"
  if (window.matchMedia(`(min-width: ${TABLET_MIN_WIDTH}px)`).matches) return "tablet"
  return "phone"
}

export function useBreakpoint(): Breakpoint {
  const [breakpoint, setBreakpoint] = React.useState<Breakpoint>(currentBreakpoint)

  React.useEffect(() => {
    if (typeof window.matchMedia !== "function") return
    const queries = [
      ...[TABLET_MIN_WIDTH, LAPTOP_MIN_WIDTH].map((width) => window.matchMedia(`(min-width: ${width}px)`)),
      window.matchMedia(SIDEWAYS_PHONE_QUERY),
    ]
    const onChange = () => setBreakpoint(currentBreakpoint())
    queries.forEach((query) => query.addEventListener("change", onChange))
    onChange()
    return () => queries.forEach((query) => query.removeEventListener("change", onChange))
  }, [])

  return breakpoint
}
