import os
from datetime import datetime

# Privacy Mode Enabled: No local SQLite database files will be created or written to.
# All operations are handled in-memory and discarded immediately.

def init_db():
    # No-op in privacy mode: does not write database tables
    pass

def log_prediction(text: str, prediction: str, confidence: float) -> int:
    # Transient mock log ID without disk storage
    return 1

def log_image_prediction(filename: str, prediction: str, confidence: float, ela_path: str, metadata_json: str) -> int:
    # Transient mock log ID without disk storage
    return 1

def log_video_prediction(filename: str, prediction: str, confidence: float, metadata_json: str) -> int:
    # Transient mock log ID without disk storage
    return 1

def update_feedback(record_id: int, is_correct: bool):
    # No database updates in privacy mode
    pass

def update_image_feedback(record_id: int, is_correct: bool):
    # No database updates in privacy mode
    pass

def update_video_feedback(record_id: int, is_correct: bool):
    # No database updates in privacy mode
    pass

def get_prediction_history(limit: int = 20):
    # Return empty list to prevent retrieval of any logs
    return []

def get_image_prediction_history(limit: int = 20):
    # Return empty list to prevent retrieval of any logs
    return []

def get_video_prediction_history(limit: int = 20):
    # Return empty list to prevent retrieval of any logs
    return []

def delete_prediction(record_id: int):
    pass

def delete_image_prediction(record_id: int):
    pass

def delete_video_prediction(record_id: int):
    pass

def clear_all_history():
    pass

def clear_all_image_history():
    pass

def clear_all_video_history():
    pass

def get_db_stats():
    # Return empty/zero stats since no database history is tracked
    return {
        "text": {
            "total_analyzed": 0,
            "spam_detected": 0,
            "ham_detected": 0,
            "user_feedback_accuracy": None,
            "user_feedback_count": 0
        },
        "image": {
            "total_analyzed": 0,
            "edited_detected": 0,
            "authentic_detected": 0,
            "user_feedback_accuracy": None,
            "user_feedback_count": 0
        },
        "video": {
            "total_analyzed": 0,
            "edited_detected": 0,
            "authentic_detected": 0,
            "user_feedback_accuracy": None,
            "user_feedback_count": 0
        }
    }
