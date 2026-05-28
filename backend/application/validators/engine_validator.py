# backend/application/validators/engine_validator.py

# ------------------------------------------------------------
# ENGINE VALIDATOR
# Ensures uploaded video meets requirements.
# ------------------------------------------------------------

class EngineValidator:
    @staticmethod
    def validate_video(filename: str):
        allowed = ["mp4", "mov", "avi", "mkv"]
        ext = filename.split(".")[-1].lower()

        if ext not in allowed:
            raise ValueError("Unsupported video format")
