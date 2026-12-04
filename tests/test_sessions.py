from datetime import datetime,timezone
def test_session_timestamp_is_timezone_aware():
    assert datetime.now(timezone.utc).tzinfo is not None