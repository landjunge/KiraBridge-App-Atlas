"""Linux descriptors are requirements only. Do not infer a live desktop from a CLI."""

from . import core


def describe(c, app, action, route):
    core.generic(c, action, route)
    before = c["verification"]["before"]
    if route["kind"] == "cli":
        before.extend(["resolve_executable_on_target_host", "check_effective_uid_and_path_access"])
        c["measurement"]["retest_on_change"].extend(["executable", "locale", "filesystem"])
        if route.get("tool") in {"linux-copy", "linux-cat"} and action.get("capability") == "file.copy":
            before.extend(["bind_device_inode_and_parent", "reject_symlink_or_same_inode",
                           "snapshot_source_bytes_and_identity"])
            c["verification"]["after"].extend(["distinct_regular_file_at_destination",
                                                "destination_bytes_match_source_snapshot",
                                                "source_unchanged"])
            core.terms(c, "Sicherungskopie anlegen", "make a backup copy")
    elif route["kind"] in {"accessibility", "menu", "visual", "hotkey"}:
        core.reference(c, "window", "window", "session_window_identity", "user", "seat", "session",
                       lifetime="current_window_generation")
        before.extend(["identify_wayland_or_x11_session", "verify_session_access"])
        if route["kind"] == "accessibility":
            before.append("verify_at_spi_bus_and_unique_role")
        if route["kind"] in {"visual", "hotkey"}:
            before.append("verify_compositor_or_portal_permission")
        c["gaps"].append("linux.desktop_backend_unverified")
