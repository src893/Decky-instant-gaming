"""Google Cloud Translation v3 (REST), called with a bearer token from `gcloud`."""

import json
import urllib.request
from collections.abc import Sequence
from typing import Protocol

from tools.translation.targets import SOURCE_LANGUAGE, Engine, Target

ENDPOINT = "https://translation.googleapis.com/v3/projects/{project}:translateText"
LLM_MODEL = "projects/{project}/locations/global/models/general/translation-llm"
TIMEOUT_SECONDS = 60


class Transport(Protocol):
    def post(self, url: str, body: dict[str, object]) -> dict[str, object]: ...


class UrllibTransport:
    def __init__(self, token: str) -> None:
        self._token = token

    def post(self, url: str, body: dict[str, object]) -> dict[str, object]:
        request = urllib.request.Request(  # noqa: S310
            url,
            json.dumps(body).encode(),
            {
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as reply:  # noqa: S310
            answer: dict[str, object] = json.load(reply)
        return answer


class GoogleTranslator:
    """Adapter: the Translator port on top of the translateText method."""

    def __init__(self, transport: Transport, project: str) -> None:
        self._transport = transport
        self._project = project

    def translate(self, texts: Sequence[str], target: Target) -> list[str]:
        body: dict[str, object] = {
            "contents": list(texts),
            "mimeType": "text/html",
            "sourceLanguageCode": SOURCE_LANGUAGE,
            "targetLanguageCode": target.code,
        }
        if target.engine is Engine.LLM:
            body["model"] = LLM_MODEL.format(project=self._project)
        answer = self._transport.post(ENDPOINT.format(project=self._project), body)
        return [str(item["translatedText"]) for item in _items(answer)]


def _items(answer: dict[str, object]) -> list[dict[str, str]]:
    found = answer.get("translations", [])
    return list(found) if isinstance(found, list) else []
