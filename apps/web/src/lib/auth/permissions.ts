export type PermissionLike = {
  resource: string;
  action: string;
};

export type RoleLike = {
  code: string;
  name?: string;
  permissions?: PermissionLike[];
};

export type AuthProfile = {
  id: string;
  username: string;
  display_name: string;
  email?: string | null;
  roles?: RoleLike[];
};

/** Flatten role permissions into `resource:action` keys. */
export function permissionKeysFromProfile(profile: AuthProfile | null | undefined): Set<string> {
  const keys = new Set<string>();
  for (const role of profile?.roles || []) {
    for (const permission of role.permissions || []) {
      keys.add(`${permission.resource}:${permission.action}`);
    }
  }
  return keys;
}

export function hasPermission(
  keys: Set<string>,
  resource: string,
  action: string,
): boolean {
  return (
    keys.has(`${resource}:${action}`)
    || keys.has(`${resource}:*`)
    || keys.has("*:*")
  );
}

export function hasAnyPermission(
  keys: Set<string>,
  requirements: Array<{ resource: string; action: string }>,
): boolean {
  return requirements.some((item) => hasPermission(keys, item.resource, item.action));
}

export function isAdminRole(profile: AuthProfile | null | undefined): boolean {
  return (profile?.roles || []).some((role) => role.code === "admin");
}
