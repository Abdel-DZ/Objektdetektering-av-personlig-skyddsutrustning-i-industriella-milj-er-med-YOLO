# backend/application/validators/video_validator.py

# ------------------------------------------------------------
# VIDEO VALIDATION RULES
# Ensures uploaded video files meet required constraints.
# ------------------------------------------------------------

class VideoValidator:
    # Validate uploaded video file
    @staticmethod
    def validate_file(filename: str):
        allowed = ["mp4", "mov", "avi", "mkv"]
        ext = filename.split(".")[-1].lower()

        if ext not in allowed:
            raise ValueError("Unsupported video format")
