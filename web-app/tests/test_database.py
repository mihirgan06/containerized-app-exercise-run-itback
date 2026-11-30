from unittest.mock import Mock, patch

import database


def test_capture_history_and_stats():
    captures, predictions = Mock(), Mock()
    database.get_database.cache_clear()
    with patch.object(database, "get_database", return_value={"captures": captures, "predictions": predictions}):
        database.save_capture({"capture_id": "one"})
        predictions.find.return_value.sort.return_value.limit.return_value = [{"label": "cat"}]
        assert database.get_history() == [{"label": "cat"}]
        predictions.aggregate.return_value = [{"_id": "cat", "count": 2, "average_confidence": 0.85}]
        assert database.get_stats() == [{"label": "cat", "count": 2, "average_confidence": 0.85}]
