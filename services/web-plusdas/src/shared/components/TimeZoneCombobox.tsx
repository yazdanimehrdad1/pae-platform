import { useMemo, useState } from "react";
import { Check, ChevronsUpDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { cn } from "@/lib/utils";
import { BROWSER_TIME_ZONE } from "@/shared/hooks/useDisplayTimeZone";
import { namedTimeZoneGroup, timeZoneGroups, utcOffset } from "@/shared/lib/timeZones";

/** Every supported time zone, grouped by region with its current UTC offset; type to search by
 * zone, city or offset ("berlin", "+05:30"). With `emptyLabel`, no zone is a choice too: it is
 * listed first and shown when the value is empty (e.g. "The site's zone"). With `only`, just those
 * zones are listed, by name ("Pacific  America/Los_Angeles"). */
export function TimeZoneCombobox({ id, value, onChange, invalid, emptyLabel, only, className }: {
  id?: string;
  value: string;
  onChange: (zone: string) => void;
  invalid?: boolean;
  emptyLabel?: string;
  only?: { region: string; zones: readonly { zone: string; name: string }[] };
  className?: string;
}) {
  const [isOpen, setIsOpen] = useState(false);
  // Built when opened, so the offsets are the current ones.
  const groups = useMemo(() => {
    if (!isOpen) return [];
    return only ? [namedTimeZoneGroup(only.region, only.zones, value)] : timeZoneGroups(value ? [value] : []);
  }, [isOpen, value, only]);
  const named = only?.zones.find(option => option.zone === value)?.name;

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger asChild>
        <Button
          id={id} type="button" variant="outline" role="combobox" aria-expanded={isOpen} aria-invalid={invalid}
          className={cn("w-full justify-between font-normal", invalid && "border-destructive", className)}
        >
          {value ? <span>{named ? `${named} · ` : ""}{value} <span className="text-muted-foreground">({utcOffset(value)})</span></span> : <span className="text-muted-foreground">{emptyLabel ?? "Choose a time zone"}</span>}
          <ChevronsUpDown aria-hidden className="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[--radix-popover-trigger-width] min-w-[min(22rem,calc(100vw-2rem))] p-0" align="start">
        <Command>
          <CommandInput placeholder="Search a city, zone or offset" />
          <CommandList className="max-h-72">
            <CommandEmpty>No time zone matches.</CommandEmpty>
            {emptyLabel && (
              <CommandGroup>
                <CommandItem value={emptyLabel} onSelect={() => { onChange(""); setIsOpen(false); }}>
                  <Check aria-hidden className={cn("mr-2 h-4 w-4", value === "" ? "opacity-100" : "opacity-0")} />
                  {emptyLabel}
                </CommandItem>
              </CommandGroup>
            )}
            {groups.map(group => (
              <CommandGroup key={group.region} heading={group.region}>
                {group.zones.map(option => (
                  <CommandItem
                    key={option.zone}
                    value={`${option.zone} ${option.city} ${option.offset}`}
                    onSelect={() => { onChange(option.zone); setIsOpen(false); }}
                  >
                    <Check aria-hidden className={cn("mr-2 h-4 w-4", option.zone === value ? "opacity-100" : "opacity-0")} />
                    {only && option.city !== option.zone
                      ? <span>{option.city} <span className="text-xs text-muted-foreground">{option.zone}</span></span>
                      : option.zone}
                    {option.zone === BROWSER_TIME_ZONE && <span className="ml-2 text-xs text-muted-foreground">your zone</span>}
                    <span className="ml-auto text-xs tabular-nums text-muted-foreground">{option.offset}</span>
                  </CommandItem>
                ))}
              </CommandGroup>
            ))}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
