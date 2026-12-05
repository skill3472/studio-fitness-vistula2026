import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { ApiError } from "../api/client";
import { getUser, login, register } from "../api/auth";
import { storage } from "../lib/storage";
import { isTokenValid, tokenExpiresAt, tokenUserId } from "../lib/token";

const TOKEN_KEY = "vf.token";
const EXPIRED_TEXT = "Sesja wygasła. Zaloguj się ponownie.";

const AuthContext = createContext(null);

const initialSession = () => {
  const stored = storage.get(TOKEN_KEY);
  if (!stored || isTokenValid(stored)) return { token: stored, flash: null };
  storage.remove(TOKEN_KEY);
  return { token: null, flash: { type: "error", text: EXPIRED_TEXT, path: "/login" } };
};

export function AuthProvider({ children }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [initial] = useState(initialSession);
  const [token, setToken] = useState(initial.token);
  const [user, setUser] = useState(null);
  const [userError, setUserError] = useState(null);
  const [flash, setFlash] = useState(initial.flash);

  const loggedIn = isTokenValid(token);

  const previousPath = useRef(pathname);

  useEffect(() => {
    const previous = previousPath.current;
    previousPath.current = pathname;
    if (previous !== pathname) setFlash(current => (current?.path === previous ? null : current));
  }, [pathname]);

  const endSession = useCallback(
    (text, type = "error") => {
      storage.remove(TOKEN_KEY);
      setToken(null);
      setUser(null);
      setUserError(null);
      setFlash(text ? { type, text, path: "/login" } : null);
      navigate("/login", { replace: true });
    },
    [navigate],
  );

  const withAuth = useCallback(
    async (apiCall, ...args) => {
      if (!isTokenValid(token)) {
        endSession(EXPIRED_TEXT);
        throw new ApiError(401, EXPIRED_TEXT, true);
      }
      try {
        return await apiCall(token, ...args);
      } catch (error) {
        if (error.status === 401) {
          endSession(EXPIRED_TEXT);
          throw new ApiError(401, EXPIRED_TEXT, true);
        }
        throw error;
      }
    },
    [token, endSession],
  );

  const reloadUser = useCallback(async () => {
    setUserError(null);
    try {
      setUser(await withAuth(getUser, tokenUserId(token)));
    } catch (error) {
      if (!error.handled) setUserError(error.message);
    }
  }, [withAuth, token]);

  useEffect(() => {
    if (loggedIn && !user && !userError) reloadUser();
  }, [loggedIn, user, userError, reloadUser]);

  const startSession = async newToken => {
    const currentUser = await getUser(newToken, tokenUserId(newToken));
    storage.set(TOKEN_KEY, newToken);
    setUser(currentUser);
    setUserError(null);
    setToken(newToken);
  };

  const signIn = async (email, password) => {
    const { access_token } = await login(email, password);
    await startSession(access_token);
  };

  const signUp = async (email, password) => {
    await register(email, password);
    setFlash({ type: "success", text: "Konto zostało utworzone. Witaj w Vistula Fitness!", path: "/profile" });
    await signIn(email, password);
  };

  const logout = useCallback(() => endSession("Wylogowano.", "success"), [endSession]);
  const expire = useCallback(() => endSession(EXPIRED_TEXT), [endSession]);

  const value = {
    token,
    user,
    userError,
    loggedIn,
    expiresAt: tokenExpiresAt(token),
    flash: flash?.path === pathname ? flash : null,
    signIn,
    signUp,
    logout,
    expire,
    withAuth,
    reloadUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
