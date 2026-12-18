import zoneinfo

from app.api.insights import zone


def test_old_zone_names_work_without_system_data():
    """Browsers send names like Asia/Calcutta, which slim images no longer ship."""
    zoneinfo.reset_tzpath(to=[])
    zoneinfo.ZoneInfo.clear_cache()
    try:
        assert zone("Asia/Calcutta").key == "Asia/Calcutta"
    finally:
        zoneinfo.reset_tzpath()
        zoneinfo.ZoneInfo.clear_cache()
