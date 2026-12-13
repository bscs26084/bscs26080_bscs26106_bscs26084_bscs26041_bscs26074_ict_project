"""Offline tests for the integrated demo-event workflow; no real email is sent."""
import unittest
from unittest.mock import patch
import app
import model


class AutomaticEventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, _ = model.train()
        app.ESTIMATOR = cls.model

    def event(self, **overrides):
        data = {
            'exit_requested': 1,
            'exit_observed': 1,
            'pickup_verified': 0,
            'staff_release_confirmed': 0,
            'help_requested': 0,
            'camera_available': 1,
        }
        data.update(overrides)
        return data

    def test_urgent_crossing_with_opt_in_email_calls_sender(self):
        app.LAST_AUTO_EMAIL = 0.0
        with patch.object(app.email_oauth, 'send_exit_review_email', return_value={
            'sent': True, 'recipient': 'demo-recipient@example.test', 'message_id': 'mock-id', 'time': 'test'
        }) as send:
            result = app.process_automatic_event({'event': self.event(), 'send_email': True})
        self.assertEqual(result['decision']['decision'], 'urgent_review')
        self.assertTrue(result['email']['sent'])
        send.assert_called_once()

    def test_urgent_crossing_without_email_opt_in_does_not_send(self):
        with patch.object(app.email_oauth, 'send_exit_review_email') as send:
            result = app.process_automatic_event({'event': self.event(), 'send_email': False})
        self.assertEqual(result['decision']['decision'], 'urgent_review')
        self.assertFalse(result['email']['attempted'])
        send.assert_not_called()

    def test_authorized_crossing_does_not_send_email(self):
        with patch.object(app.email_oauth, 'send_exit_review_email') as send:
            result = app.process_automatic_event({'event': self.event(
                pickup_verified=1, staff_release_confirmed=1
            ), 'send_email': True})
        self.assertEqual(result['decision']['decision'], 'normal')
        send.assert_not_called()

    def test_invalid_send_email_flag_is_rejected(self):
        with self.assertRaises(ValueError):
            app.process_automatic_event({'event': self.event(), 'send_email': 1})

    def test_configured_recipient(self):
        self.assertNotIn('itu.edu.pk', app.email_oauth.RECIPIENT)


if __name__ == '__main__':
    unittest.main(verbosity=2)
