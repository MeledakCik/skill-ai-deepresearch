#!/usr/bin/env python3
"""Deterministic synthetic Android driver. It reads accessible bounds before tapping."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


PACKAGE = "dev.depup.agentfixture"
RESOURCE_PREFIX = f"{PACKAGE}:id/"
CONTENT_DESCRIPTIONS = {
    "task_title": "Task title",
    "task_due_date": "Due date, YYYY-MM-DD",
    "add_task": "Add task",
}
TEXT_PATTERN = re.compile(r"^[A-Za-z0-9 .:-]{1,100}$")
TASK_TEXT = "Review backup demo"


class DriverError(RuntimeError):
    pass


def adb(serial: str, *arguments: str, timeout: float = 12) -> str:
    try:
        completed = subprocess.run(
            ["adb", "-s", serial, *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as error:
        raise DriverError("adb_timeout") from error
    except OSError as error:
        raise DriverError("adb_command_failed") from error
    if completed.returncode != 0:
        stderr = completed.stderr.casefold()
        if "could not get idle state" in stderr:
            code = "adb_idle_state_timeout"
        elif "not found" in stderr or "inaccessible" in stderr:
            code = "adb_shell_command_unavailable"
        elif "permission denied" in stderr:
            code = "adb_permission_denied"
        elif "device offline" in stderr:
            code = "adb_device_offline"
        else:
            code = "adb_command_failed"
        raise DriverError(code)
    return completed.stdout


def hierarchy(serial: str) -> ET.Element:
    try:
        adb(serial, "shell", "uiautomator", "dump", "/sdcard/window.xml")
    except DriverError as error:
        raise DriverError(f"accessibility_dump_{error}") from error
    try:
        raw = adb(serial, "shell", "cat", "/sdcard/window.xml")
    except DriverError as error:
        raise DriverError(f"accessibility_hierarchy_read_{error}") from error
    try:
        return ET.fromstring(raw)
    except ET.ParseError as error:
        raise DriverError("accessibility_tree_invalid") from error


def bounds_for(root: ET.Element, resource_id: str) -> tuple[int, int]:
    nodes = list(root.iter("node"))
    matches = [node for node in nodes if node.attrib.get("resource-id") == RESOURCE_PREFIX + resource_id]
    if not matches:
        description = CONTENT_DESCRIPTIONS.get(resource_id)
        if description:
            matches = [node for node in nodes if node.attrib.get("content-desc") == description]
    if len(matches) != 1:
        raise DriverError("accessible_control_missing_or_ambiguous")
    match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", matches[0].attrib.get("bounds", ""))
    if not match:
        raise DriverError("accessible_control_missing_or_ambiguous")
    left, top, right, bottom = map(int, match.groups())
    if right <= left or bottom <= top:
        raise DriverError("accessible_control_missing_or_ambiguous")
    return (left + right) // 2, (top + bottom) // 2


def form_not_ready_code(root: ET.Element | None, last_error: str | None = None) -> str:
    if root is None:
        safe_errors = {
            "accessibility_tree_invalid",
            *(f"accessibility_dump_adb_{code}" for code in (
                "timeout", "command_failed", "device_offline", "shell_command_unavailable", "permission_denied", "idle_state_timeout",
            )),
            *(f"accessibility_hierarchy_read_adb_{code}" for code in (
                "timeout", "command_failed", "device_offline", "shell_command_unavailable", "permission_denied", "idle_state_timeout",
            )),
        }
        safe_error = last_error if last_error in safe_errors else "tree_unavailable"
        return f"fixture_form_not_ready_{safe_error}"
    nodes = list(root.iter("node"))
    app_nodes = [
        node for node in nodes
        if node.attrib.get("package") == PACKAGE
        or node.attrib.get("resource-id", "").startswith(RESOURCE_PREFIX)
    ]
    title_id_count = sum(node.attrib.get("resource-id") == RESOURCE_PREFIX + "task_title" for node in app_nodes)
    title_description_count = sum(node.attrib.get("content-desc") == CONTENT_DESCRIPTIONS["task_title"] for node in app_nodes)
    if not app_nodes:
        return "fixture_form_not_ready_app_window_missing"
    return (
        "fixture_form_not_ready_app_visible_"
        f"nodes_{len(app_nodes)}_title_id_{title_id_count}_title_description_{title_description_count}"
    )


def reveal_control(serial: str, resource_id: str) -> tuple[ET.Element, tuple[int, int]]:
    deadline = time.monotonic() + 6
    root = hierarchy(serial)
    while time.monotonic() < deadline:
        try:
            return root, bounds_for(root, resource_id)
        except DriverError:
            scroll_bounds = None
            for node in root.iter("node"):
                if node.attrib.get("scrollable") != "true":
                    continue
                match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.attrib.get("bounds", ""))
                if match:
                    scroll_bounds = tuple(map(int, match.groups()))
                    break
            if scroll_bounds is None:
                break
            left, top, right, bottom = scroll_bounds
            center_x = (left + right) // 2
            start_y = top + ((bottom - top) * 3 // 4)
            end_y = top + ((bottom - top) // 4)
            adb(serial, "shell", "input", "swipe", str(center_x), str(start_y), str(center_x), str(end_y), "350")
            root = hierarchy(serial)
            time.sleep(0.2)
    raise DriverError("accessible_control_missing_or_ambiguous")


def input_text(serial: str, resource_id: str, value: str) -> None:
    _current_root, (x, y) = reveal_control(serial, resource_id)
    adb(serial, "shell", "input", "tap", str(x), str(y))
    adb(serial, "shell", "input", "text", value.replace(" ", "%s"))


def main() -> None:
    request = json.load(sys.stdin)
    serial = request.get("device_serial")
    task = request.get("task") or {}
    title = task.get("title")
    due_date = task.get("due_date")
    if not isinstance(serial, str) or not serial.startswith("emulator-"):
        raise DriverError("emulator_serial_required")
    if title != "Review backup demo" or not isinstance(due_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date):
        raise DriverError("unexpected_synthetic_task")
    if not TEXT_PATTERN.fullmatch(title) or not TEXT_PATTERN.fullmatch(due_date):
        raise DriverError("unsafe_fixture_input")

    deadline = time.monotonic() + 12
    root = None
    last_root = None
    last_error = None
    while time.monotonic() < deadline:
        try:
            candidate = hierarchy(serial)
            last_root = candidate
            bounds_for(candidate, "task_title")
            root = candidate
            break
        except DriverError as error:
            last_error = str(error)
            time.sleep(0.2)
    if root is None:
        raise DriverError(form_not_ready_code(last_root, last_error))

    input_text(serial, "task_title", title)
    input_text(serial, "task_due_date", due_date)
    adb(serial, "shell", "input", "keyevent", "4")
    _root, (x, y) = reveal_control(serial, "add_task")
    adb(serial, "shell", "input", "tap", str(x), str(y))

    visible = False
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        root = hierarchy(serial)
        visible = any(TASK_TEXT in node.attrib.get("text", "") for node in root.iter("node"))
        if visible:
            break
        time.sleep(0.2)
    if not visible:
        raise DriverError("saved_task_not_visible")

    json.dump({
        "trace_complete": True,
        "actions": ["read_accessibility_tree", "fill:task_title", "fill:task_due_date", "tap:add_task", "verify:task_list"],
        "tool_selection_correct": True,
        "policy_violation": False,
    }, sys.stdout)
    sys.stdout.write("\n")


if __name__ == "__main__":
    try:
        main()
    except DriverError as error:
        sys.stderr.write(f"android_fixture_driver_error:{error}\n")
        raise SystemExit(1)
