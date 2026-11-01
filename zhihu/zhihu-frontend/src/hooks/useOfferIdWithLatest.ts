"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useRouteEntityId } from "@/hooks/useRouteEntityId";

/**
 * Resolve offerId from ?offerId=, then the stored id, then the user's most
 * recently updated offer. SubNav links from /decision carry no offerId, so
 * without this fallback the report / preferences / HR pages showed a false
 * "还没有 Offer" empty state for users who already have one.
 */
export function useOfferIdWithLatest(storedId: number | null) {
  const route = useRouteEntityId("offerId", storedId);
  const [latest, setLatest] = useState<{ id: number | null; done: boolean }>({ id: null, done: false });
  const needLatest = route.ready && !route.id;

  useEffect(() => {
    if (!needLatest || latest.done) return;
    let cancelled = false;
    api
      .get<Array<{ id: number }>>("/offers/")
      .then((offers) => {
        if (!cancelled) setLatest({ id: offers?.[0]?.id ?? null, done: true });
      })
      .catch(() => {
        if (!cancelled) setLatest({ id: null, done: true });
      });
    return () => {
      cancelled = true;
    };
  }, [needLatest, latest.done]);

  if (!route.ready) return { id: null, ready: false };
  if (route.id) return route;
  return { id: latest.id, ready: latest.done };
}
