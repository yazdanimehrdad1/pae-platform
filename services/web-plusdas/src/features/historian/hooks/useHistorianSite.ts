import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { sitesApi } from "@/api";

/** The site the Historian shows: the one the Devices page passed in, else the first. Switching to
 * another site calls `onSiteSwitch` (a stable callback: trends hold one site's points). */
export function useHistorianSite(onSiteSwitch: () => void) {
  const location = useLocation();
  const [selectedSiteId, setSelectedSiteId] = useState<string>('');
  const { data: sites = [] } = useQuery({
    queryKey: ['sites'],
    queryFn: sitesApi.getAll,
  });

  useEffect(() => {
    if (selectedSiteId || sites.length === 0) return;
    const stateSiteId = location.state?.selectedSite?.id;
    setSelectedSiteId(stateSiteId && sites.some(site => site.id === stateSiteId) ? stateSiteId : sites[0].id);
  }, [sites, selectedSiteId, location.state]);

  const previousSiteIdRef = useRef<string | null>(null);
  useEffect(() => {
    if (!selectedSiteId) return;
    if (previousSiteIdRef.current && previousSiteIdRef.current !== selectedSiteId) onSiteSwitch();
    previousSiteIdRef.current = selectedSiteId;
  }, [selectedSiteId, onSiteSwitch]);

  return { sites, selectedSiteId, setSelectedSiteId, selectedSite: sites.find(site => site.id === selectedSiteId) };
}
