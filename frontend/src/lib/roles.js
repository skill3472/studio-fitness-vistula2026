export const ROLES = { CLIENT: "client", ADMIN: "admin", TRAINER: "trainer" };

export const ROLE_LABELS = {
  [ROLES.CLIENT]: "Klient",
  [ROLES.ADMIN]: "Recepcja (admin)",
  [ROLES.TRAINER]: "Trener",
};

const HOME = {
  [ROLES.ADMIN]: "/admin/clients",
  [ROLES.TRAINER]: "/trainer/sessions",
  [ROLES.CLIENT]: "/profile",
};

export const homeForRole = role => HOME[role] ?? "/profile";
