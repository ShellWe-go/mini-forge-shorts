"""Facebook/Instagram tools-ன் உண்மையான parameters-ஐக் காட்டும் (பதிவேற்றத்துக்கு முன் ஒருமுறை இயக்கவும்).

பயன்பாடு:  COMPOSIO_API_KEY=... python -m tools.inspect_tools [toolkit ...]
இயல்பு: facebook instagram youtube
வெளியீட்டில் வீடியோ தொடர்பான tools-ன் பெயர்களும் required fields-உம் வரும்.
"""
import json
import sys

from composio import Composio

from shorts_bot import config

KEYWORDS = ("REEL", "VIDEO", "MEDIA", "PUBLISH", "CONTAINER")


def main() -> None:
    toolkits = [t.lower() for t in sys.argv[1:]] or ["facebook", "instagram", "youtube"]
    c = Composio(api_key=config.COMPOSIO_API_KEY,
                 toolkit_versions={t: "latest" for t in toolkits})
    tools = c.tools.get(config.COMPOSIO_USER_ID, toolkits=toolkits)
    for t in tools:
        fn = t.get("function", t) if isinstance(t, dict) else t
        name = fn.get("name", "?")
        if not any(k in name.upper() for k in KEYWORDS):
            continue
        params = fn.get("parameters", {})
        print(f"\n== {name}")
        print("   required:", params.get("required", []))
        print("   fields  :", json.dumps(list(params.get("properties", {}).keys()), ensure_ascii=False))


if __name__ == "__main__":
    main()
