import unittest
from unittest.mock import patch

from beluvu import google_auth as auth


class GoogleTest(unittest.TestCase):
    def setUp(self):
        auth.cancel()
        self.addCleanup(auth.cancel)

    def test_pkce_rfc7636(self):
        self.assertEqual(auth._challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk'),
                         'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM')

    def test_disabled_provider(self):
        with patch.object(auth, '_request', return_value={'external':{'google':False}}), \
                patch.object(auth.webbrowser, 'open') as browser:
            with self.assertRaisesRegex(ValueError, 'не включён'):
                auth.sign_in()
            browser.assert_not_called()

    def test_new_account_requires_google_and_consumes_pending_session(self):
        with patch.object(auth, '_authorize', return_value='token'), \
                patch.object(auth.coins, '_wallet_key', return_value='local'), \
                patch.object(auth.coins, 'set_account_key') as save, \
                patch.object(auth, '_request', side_effect=[{'needsNick':True}, {'nick':'Alex','key':'local'}]) as rpc:
            with self.assertRaises(ValueError):
                auth.register('Alex')
            self.assertEqual(auth.sign_in(), {'needsNick':True})
            save.assert_not_called()
            self.assertEqual(auth.register(' Alex '), {'nick':'Alex','registered':True})
            rpc.assert_called_with('/rest/v1/rpc/social_google', {'p_key':'local','p_nick':'Alex','p_link':False}, 'token')
            save.assert_called_once_with('local')
            with self.assertRaises(ValueError):
                auth.register('Alex')

    def test_existing_profile_link(self):
        with patch.object(auth, '_authorize', return_value='token'), \
                patch.object(auth.coins, '_wallet_key', return_value='local'), \
                patch.object(auth.coins, 'set_account_key') as save, \
                patch.object(auth, '_request', return_value={'nick':'Alex','key':'local'}) as rpc:
            self.assertEqual(auth.sign_in(True), {'nick':'Alex','registered':True})
            rpc.assert_called_with('/rest/v1/rpc/social_google', {'p_key':'local','p_nick':None,'p_link':True}, 'token')
            save.assert_called_once_with('local')

    def test_timeout_and_cancel(self):
        for cancel in (True, False):
            auth._pending = ('token', float('inf') if cancel else 0)
            if cancel:
                auth.cancel()
            with self.assertRaises(ValueError):
                auth.register('Alex')

