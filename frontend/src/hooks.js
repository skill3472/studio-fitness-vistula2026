import { useCallback, useEffect, useState } from "react";
import { getHealth } from "./api/health";

export function useMediaQuery(query) {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches);

  useEffect(() => {
    const media = window.matchMedia(query);
    const update = () => setMatches(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [query]);

  return matches;
}

export function useNow(interval = 60000) {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), interval);
    return () => clearInterval(timer);
  }, [interval]);

  return now;
}

const HEALTH_INTERVAL = 30000;
const HEALTH_RETRY_INTERVAL = 10000;

export function useHealth() {
  const [status, setStatus] = useState("checking");
  const [checking, setChecking] = useState(false);

  const check = useCallback(async () => {
    setChecking(true);
    try {
      const data = await getHealth();
      setStatus(data?.status === "ok" ? "up" : "down");
    } catch {
      setStatus("down");
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    check();
  }, [check]);

  useEffect(() => {
    const timer = setInterval(check, status === "down" ? HEALTH_RETRY_INTERVAL : HEALTH_INTERVAL);
    return () => clearInterval(timer);
  }, [check, status]);

  return { status, checking, check };
}

export function useAsync(loader, deps) {
  const [state, setState] = useState({ data: undefined, loading: true, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    setState(current => ({ ...current, loading: true, error: null }));
    loader()
      .then(data => active && setState({ data, loading: false, error: null }))
      .catch(error => active && !error.handled && setState({ data: undefined, loading: false, error: error.message }));
    return () => {
      active = false;
    };
  }, [...deps, attempt]);

  return { ...state, reload: () => setAttempt(value => value + 1) };
}
