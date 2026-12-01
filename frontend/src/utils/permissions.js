// UI visibility only; backend RBAC remains authoritative.
export function isAdminUser(user) {
 const roleCode = String(user?.role_code ?? user?.roleCode ?? "").trim();
 const roleName = String(user?.role_name ?? user?.roleName ?? user?.role ?? "").trim().toLowerCase();
 return user?.is_admin === true || roleCode === "001" || roleName === "administrator";
}
