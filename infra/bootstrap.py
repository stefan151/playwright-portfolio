from django.db import transaction

from pretix.base.models import Organizer


with transaction.atomic():
    organizer, _ = Organizer.objects.get_or_create(
        slug="playwright-portfolio", defaults={"name": "Playwright Portfolio"}
    )
    team, _ = organizer.teams.update_or_create(
        name="Portfolio API",
        defaults={
            "all_events": True,
            "limit_organizer_permissions": {"organizer.events:create": True},
            "limit_event_permissions": {
                "event.settings.general:write": True,
                "event.items:write": True,
                "event.orders:read": True,
                "event.orders:write": True,
            },
        },
    )
    token, _ = team.tokens.get_or_create(name="Local Playwright tests", active=True)

print(token.token)
