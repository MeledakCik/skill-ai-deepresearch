import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


DRIVER_PATH = Path(__file__).parent / "adapters" / "android" / "adb_accessibility_driver.py"
DRIVER_SPEC = importlib.util.spec_from_file_location("android_accessibility_driver", DRIVER_PATH)
if DRIVER_SPEC is None or DRIVER_SPEC.loader is None:
    raise RuntimeError("could_not_load_android_accessibility_driver")
DRIVER = importlib.util.module_from_spec(DRIVER_SPEC)
DRIVER_SPEC.loader.exec_module(DRIVER)


class AndroidAccessibilityDriverTests(unittest.TestCase):
    def test_prefers_exact_resource_id(self):
        root = ET.fromstring(
            '<hierarchy><node resource-id="dev.depup.agentfixture:id/task_title" '
            'content-desc="Task title" bounds="[10,20][110,60]" />'
            '<node content-desc="Task title" bounds="[200,20][300,60]" /></hierarchy>'
        )

        self.assertEqual(DRIVER.bounds_for(root, "task_title"), (60, 40))

    def test_uses_content_description_when_resource_id_is_missing(self):
        root = ET.fromstring(
            '<hierarchy><node content-desc="Task title" bounds="[10,20][110,60]" /></hierarchy>'
        )

        self.assertEqual(DRIVER.bounds_for(root, "task_title"), (60, 40))

    def test_rejects_ambiguous_content_description(self):
        root = ET.fromstring(
            '<hierarchy><node content-desc="Task title" bounds="[10,20][110,60]" />'
            '<node content-desc="Task title" bounds="[200,20][300,60]" /></hierarchy>'
        )

        with self.assertRaisesRegex(DRIVER.DriverError, "accessible_control_missing_or_ambiguous"):
            DRIVER.bounds_for(root, "task_title")

    def test_reports_safe_accessibility_tree_failure_code(self):
        self.assertEqual(
            DRIVER.form_not_ready_code(None, "accessibility_dump_adb_shell_command_unavailable"),
            "fixture_form_not_ready_accessibility_dump_adb_shell_command_unavailable",
        )

    def test_reports_expected_control_counts_without_dumping_screen_text(self):
        root = ET.fromstring(
            '<hierarchy><node package="dev.depup.agentfixture" resource-id="" text="Synthetic task list" />'
            '<node package="dev.depup.agentfixture" resource-id="dev.depup.agentfixture:id/add_task" '
            'content-desc="Add task" bounds="[10,20][110,60]" /></hierarchy>'
        )

        self.assertEqual(
            DRIVER.form_not_ready_code(root),
            "fixture_form_not_ready_app_visible_nodes_2_title_id_0_title_description_0",
        )


if __name__ == "__main__":
    unittest.main()
