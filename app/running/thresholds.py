"""Thresholds and penalties for the running conditions score.

All numbers live in one place so they are easy to tweak and test.
Every hour starts at 100 points and penalties are subtracted for worse conditions.
"""

# European Air Quality Index (EAQI):
# 0-20 very good, 20-40 good, 40-60 moderate, 60-80 poor, above 80 very poor.
AQI_OK = 40
AQI_MODERATE = 60
AQI_POOR = 80
AQI_MODERATE_PENALTY = 15
AQI_POOR_PENALTY = 35
AQI_BAD_PENALTY = 70

# Apparent temperature in °C - running is most comfortable between 5 and 15°C.
TEMP_IDEAL_MIN = 5
TEMP_IDEAL_MAX = 15
TEMP_FROST = -5
TEMP_HOT = 25
TEMP_COLD_PENALTY = 10
TEMP_FROST_PENALTY = 30
TEMP_WARM_PENALTY = 10
TEMP_HOT_PENALTY = 30

# Precipitation probability in %.
RAIN_POSSIBLE = 30
RAIN_LIKELY = 60
RAIN_POSSIBLE_PENALTY = 10
RAIN_LIKELY_PENALTY = 25

# Wind speed in km/h.
WIND_STRONG = 30
WIND_STRONG_PENALTY = 20

# UV index - from 6 up we suggest running in the morning or evening.
UV_HIGH = 6
UV_HIGH_PENALTY = 15