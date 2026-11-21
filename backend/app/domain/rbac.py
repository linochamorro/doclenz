"""Pure account capacity and document ownership policies."""

MAX_ACTIVE_USERS = 4


def can_add_active_users(active_count: int, *, requested: int = 1) -> bool:
    if (
        isinstance(active_count, bool)
        or isinstance(requested, bool)
        or not isinstance(active_count, int)
        or not isinstance(requested, int)
        or active_count < 0
        or requested < 1
        or active_count < 1
    ):
        return False
    current_users = active_count - 1
    return active_count <= MAX_ACTIVE_USERS and current_users + requested <= MAX_ACTIVE_USERS - 1


def can_add_account(role: str, *, active_admins: int, active_users: int) -> bool:
    """Check the one-admin/three-user composition, including bootstrap admin."""
    if (
        role not in {"admin", "user"}
        or isinstance(active_admins, bool)
        or isinstance(active_users, bool)
        or not isinstance(active_admins, int)
        or not isinstance(active_users, int)
        or active_admins < 0
        or active_users < 0
        or active_admins + active_users >= MAX_ACTIVE_USERS
    ):
        return False
    if role == "admin":
        return active_admins == 0 and active_users == 0
    return active_admins == 1 and active_users < MAX_ACTIVE_USERS - 1


def can_delete_document(role: str, *, current_user_id: str, uploaded_by: str) -> bool:
    if role == "admin":
        return True
    return role == "user" and bool(current_user_id) and current_user_id == uploaded_by
