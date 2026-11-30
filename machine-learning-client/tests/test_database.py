from unittest.mock import Mock, patch

import database


def test_save_prediction():
    predictions = Mock()
    database.get_database.cache_clear()
    with patch.object(database, "get_database", return_value={"predictions": predictions}):
        database.save_prediction({"capture_id": "one", "label": "cat"})
    assert predictions.update_one.called
