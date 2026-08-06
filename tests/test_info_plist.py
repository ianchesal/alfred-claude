import os
import plistlib
import unittest

PLIST_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "info.plist"
)

KEYWORD_UID = "A1B2C3D4-0001-4000-8000-000000000001"
SCRIPT_UID = "A1B2C3D4-0002-4000-8000-000000000002"
NOTIFICATION_UID = "A1B2C3D4-0003-4000-8000-000000000003"


class TestInfoPlist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PLIST_PATH, "rb") as handle:
            cls.plist = plistlib.load(handle)
        cls.objects = {obj["uid"]: obj for obj in cls.plist["objects"]}

    def test_required_top_level_keys_present(self):
        for key in [
            "bundleid", "category", "connections", "createdby", "description",
            "disabled", "name", "objects", "readme", "uidata", "version", "webaddress",
        ]:
            with self.subTest(key=key):
                self.assertIn(key, self.plist)

    def test_bundle_id(self):
        self.assertEqual(self.plist["bundleid"], "com.ianchesal.alfred-claude")

    def test_keyword_object(self):
        config = self.objects[KEYWORD_UID]["config"]
        self.assertEqual(self.objects[KEYWORD_UID]["type"], "alfred.workflow.input.keyword")
        self.assertEqual(config["keyword"], "claude")
        # 1 == optional, so the bare keyword opens an empty chat.
        self.assertEqual(config["argumenttype"], 1)
        self.assertTrue(config["withspace"])

    def test_script_object_invokes_our_script_explicitly(self):
        obj = self.objects[SCRIPT_UID]
        config = obj["config"]
        self.assertEqual(obj["type"], "alfred.workflow.action.script")
        # type 0 == /bin/bash. type 8 (external script) would depend on the
        # executable bit surviving git -> zip -> Alfred import.
        self.assertEqual(config["type"], 0)
        # scriptargtype 1 == argv, which is what populates "$1".
        self.assertEqual(config["scriptargtype"], 1)
        self.assertIn("/usr/bin/python3", config["script"])
        self.assertIn("./bin/new_chat.py", config["script"])
        self.assertIn('"$1"', config["script"])

    def test_script_falls_back_when_python_never_starts(self):
        # If /usr/bin/python3 never starts (e.g. Command Line Tools missing),
        # `out` stays empty and the notification would otherwise fire silent
        # failure. Guard against this fallback message being edited away.
        config = self.objects[SCRIPT_UID]["config"]
        self.assertIn("Install Apple's command line tools: xcode-select --install", config["script"])

    def test_notification_is_suppressed_on_success(self):
        obj = self.objects[NOTIFICATION_UID]
        self.assertEqual(obj["type"], "alfred.workflow.output.notification")
        # Without this, every successful new chat raises an empty notification.
        self.assertTrue(obj["config"]["onlyshowifquerypopulated"])

    def test_wiring_keyword_to_script_to_notification(self):
        connections = self.plist["connections"]
        self.assertEqual(
            [c["destinationuid"] for c in connections[KEYWORD_UID]], [SCRIPT_UID]
        )
        self.assertEqual(
            [c["destinationuid"] for c in connections[SCRIPT_UID]], [NOTIFICATION_UID]
        )

    def test_every_referenced_uid_exists(self):
        for source, links in self.plist["connections"].items():
            with self.subTest(source=source):
                self.assertIn(source, self.objects)
                for link in links:
                    self.assertIn(link["destinationuid"], self.objects)

    def test_every_object_has_canvas_position(self):
        for uid in self.objects:
            with self.subTest(uid=uid):
                self.assertIn(uid, self.plist["uidata"])


if __name__ == "__main__":
    unittest.main()
