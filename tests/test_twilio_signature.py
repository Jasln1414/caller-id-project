import base64
import hashlib
import hmac
import unittest

from main import is_valid_twilio_signature


class TwilioSignatureTests(unittest.TestCase):
    def setUp(self):
        self.url = "https://calls.example.test/twilio/voice"
        self.auth_token = "test-auth-token"
        self.params = {
            "CallSid": ["CA123"],
            "From": ["+14155550123"],
            "To": ["+15005550006"],
        }
        payload = self.url + "CallSidCA123From+14155550123To+15005550006"
        digest = hmac.new(
            self.auth_token.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha1,
        ).digest()
        self.signature = base64.b64encode(digest).decode("ascii")

    def test_accepts_valid_signature_independent_of_parameter_order(self):
        reordered_params = {
            "To": ["+15005550006"],
            "CallSid": ["CA123"],
            "From": ["+14155550123"],
        }

        self.assertTrue(
            is_valid_twilio_signature(
                self.url,
                reordered_params,
                self.signature,
                self.auth_token,
            )
        )

    def test_rejects_tampered_form_parameters(self):
        tampered_params = {
            **self.params,
            "From": ["+14155550999"],
        }

        self.assertFalse(
            is_valid_twilio_signature(
                self.url,
                tampered_params,
                self.signature,
                self.auth_token,
            )
        )


if __name__ == "__main__":
    unittest.main()
