from unittest.mock import patch
from django.test import SimpleTestCase
from ai_services import services


class ProviderRoutingTests(SimpleTestCase):
    @patch("ai_services.services.client")
    def test_groq_is_used_by_default(self, mock_client):
        mock_client.chat.completions.create.return_value = type(
            "Response",
            (),
            {
                "choices": [
                    type(
                        "Choice",
                        (),
                        {"message": type("Message", (), {"content": "groq reply"})()},
                    )
                ]
            },
        )()

        services._chat([{"role": "user", "content": "hi"}])

        mock_client.chat.completions.create.assert_called_once()
        kwargs = mock_client.chat.completions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], services.GROQ_MODEL)
        self.assertEqual(kwargs["messages"][0]["content"], "hi")

    @patch("ai_services.services.openai_client")
    def test_openai_provider_is_used_when_requested(self, mock_openai_client):
        mock_openai_client.chat.completions.create.return_value = type(
            "Response",
            (),
            {
                "choices": [
                    type(
                        "Choice",
                        (),
                        {"message": type("Message", (), {"content": "openai reply"})()},
                    )
                ]
            },
        )()

        services._chat([{"role": "user", "content": "hi"}], provider="openai")

        mock_openai_client.chat.completions.create.assert_called_once()
        kwargs = mock_openai_client.chat.completions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], services.OPENAI_MODEL)
        self.assertEqual(kwargs["messages"][0]["content"], "hi")
