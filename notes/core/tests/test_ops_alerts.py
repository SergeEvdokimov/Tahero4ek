__all__ = ["OpsAlertsHelpersTests"]

from django.test import SimpleTestCase

from core import ops_alerts


class OpsAlertsHelpersTests(SimpleTestCase):
    def test_disk_levels(self):
        self.assertIsNone(ops_alerts.disk_alert_level(84))
        self.assertEqual(ops_alerts.disk_alert_level(85), "warn")
        self.assertEqual(ops_alerts.disk_alert_level(94), "warn")
        self.assertEqual(ops_alerts.disk_alert_level(95), "crit")

    def test_backup_stale(self):
        self.assertFalse(ops_alerts.backup_is_stale(3 * 86400))
        self.assertFalse(ops_alerts.backup_is_stale(4 * 86400))
        self.assertTrue(ops_alerts.backup_is_stale(4 * 86400 + 1))

    def test_health_threshold(self):
        self.assertFalse(ops_alerts.health_should_notify(2))
        self.assertTrue(ops_alerts.health_should_notify(3))
