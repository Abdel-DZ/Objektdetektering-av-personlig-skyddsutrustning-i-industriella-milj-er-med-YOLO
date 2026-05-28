# backend/application/validators/stats_validator.py

# ------------------------------------------------------------
# STATS VALIDATION RULES
# Ensures incoming stats data meets required constraints.
# ------------------------------------------------------------

class StatsValidator:
    # Validate date format (YYYY-MM-DD)
    @staticmethod
    def validate_date(date: str):
        if len(date) != 10 or date[4] != "-" or date[7] != "-":
            raise ValueError("Invalid date format (expected YYYY-MM-DD)")
