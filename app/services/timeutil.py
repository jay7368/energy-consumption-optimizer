from datetime import timezone


def naive_utc(moment):
    """PostgreSQL returns local-zone times; convert them to plain UTC."""
    if moment.tzinfo:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return moment