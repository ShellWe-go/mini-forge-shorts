"""Composio-ல் எந்தக் கணக்குகள் இணைந்துள்ளன (ACTIVE) என்று காட்டும்.

பயன்பாடு:  COMPOSIO_API_KEY=... python -m tools.check_connections
"""
from composio import Composio

from shorts_bot import config


def main() -> None:
    c = Composio(api_key=config.COMPOSIO_API_KEY)
    res = c.connected_accounts.list(user_ids=[config.COMPOSIO_USER_ID], statuses=["ACTIVE"])
    items = list(res.items)
    if not items:
        print(f"user_id='{config.COMPOSIO_USER_ID}' க்கு ACTIVE இணைப்பு எதுவும் இல்லை.")
        print("Composio dashboard → Connected accounts-ல் YouTube/Facebook/Instagram-ஐ இதே user_id உடன் இணைக்கவும்.")
        return
    for it in items:
        tk = getattr(getattr(it, "toolkit", None), "slug", "?")
        print(f"✅ {tk}  ({it.id})")


if __name__ == "__main__":
    main()
