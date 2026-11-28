"""Transparent, documented fitness rules.

These rules are a *safety and planning* layer. They never masquerade as model
output. The ML model selects/ranks exercises; these rules constrain the plan so
it respects injuries and stays within safe general-fitness limits.
"""
from __future__ import annotations

# Body parts that should be de-emphasised for each injury constraint.
# Used as a hard safety filter on top of the model's own scoring.
INJURY_DISCOURAGED_CATEGORIES: dict[str, set[str]] = {
    "none": set(),
    "knee_pain": {"lower legs"},
    "back_pain": {"back"},
    "shoulder_injury": {"shoulders"},
}

INJURY_DISCOURAGED_MUSCLES: dict[str, set[str]] = {
    "none": set(),
    "knee_pain": {"calves", "quads", "hamstrings", "adductors", "abductors"},
    "back_pain": {"spine"},
    "shoulder_injury": {"delts", "traps", "levator scapulae"},
}

# Documented goal -> category preference. Used only (a) as a tie-breaker and
# (b) as the fallback ordering when the model is unavailable.
GOAL_PREFERRED_CATEGORIES: dict[str, list[str]] = {
    "muscle_gain": ["upper arms", "upper legs", "chest", "back", "shoulders"],
    "fat_loss": ["cardio", "upper legs", "waist", "back", "chest"],
    "endurance": ["cardio", "lower legs", "upper legs", "waist"],
    "mobility": ["waist", "back", "upper legs", "shoulders"],
    "general_fitness": ["cardio", "waist", "upper legs", "chest", "upper arms"],
}

# General, non-exercise-specific technique cues per category. These are broad
# movement-quality reminders, not per-exercise prescriptions.
CATEGORY_INSTRUCTIONS: dict[str, str] = {
    "upper arms": "Keep elbows close to your torso, move through a full range, and control the lowering phase.",
    "lower arms": "Use a slow tempo and avoid swinging; keep wrists neutral.",
    "upper legs": "Keep knees tracking over your toes, brace your core, and control the descent.",
    "lower legs": "Rise onto the balls of your feet, pause briefly, and lower under control.",
    "back": "Keep a neutral spine, pull with your elbows, and avoid rounding your lower back.",
    "chest": "Set your shoulders back and down; press in a smooth arc without locking out hard.",
    "waist": "Brace your abs, exhale on effort, and stop if you feel lower-back strain.",
    "shoulders": "Avoid shrugging; keep the movement smooth and pain-free.",
    "neck": "Use very light resistance and a small, controlled range of motion.",
    "cardio": "Start easy, keep a conversational pace, and build intensity gradually.",
}

GENERAL_INSTRUCTIONS = "Move under control, never train through sharp pain, and rest between sets."

# Volume by experience level: (sets, rep range, rest seconds).
EXPERIENCE_VOLUME: dict[str, tuple[int, str, int]] = {
    "beginner": (2, "10-12", 60),
    "intermediate": (3, "10-12", 60),
    "advanced": (4, "8-12", 90),
}

GOAL_REPS: dict[str, str] = {
    "muscle_gain": "8-12",
    "fat_loss": "10-15",
    "endurance": "12-20",
    "general_fitness": "10-15",
    "mobility": "8-12",
}

SAFETY_NOTICE = (
    "SmartFit AI provides general fitness information, not medical advice. "
    "BMI is one rough indicator and not a complete measure of health. "
    "Stop immediately if you feel pain, dizziness or shortness of breath, and "
    "consult a qualified healthcare professional before starting a new program, "
    "especially if you have a medical condition or injury."
)

PLANNING_DISCLAIMER = (
    "Exercise names and ratings come from the dataset. Sets, reps, rest and "
    "weekly structure are general fitness guidelines from a transparent rules "
    "layer, not personalised medical prescriptions."
)

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def discouraged_categories(injury: str) -> set[str]:
    return INJURY_DISCOURAGED_CATEGORIES.get(injury, set())


def discouraged_muscles(injury: str) -> set[str]:
    return INJURY_DISCOURAGED_MUSCLES.get(injury, set())


def fallback_category(injury: str, goal: str, available: set[str]) -> str:
    """Pick a safe category from the goal ordering when the model is down."""
    blocked = discouraged_categories(injury)
    for category in GOAL_PREFERRED_CATEGORIES.get(goal, []):
        if category in available and category not in blocked:
            return category
    for category in sorted(available):
        if category not in blocked:
            return category
    return sorted(available)[0] if available else "general_fitness"


def safe_volume(experience: str, goal: str) -> tuple[int, str, int]:
    sets, _default_reps, rest = EXPERIENCE_VOLUME.get(experience, (3, "10-12", 60))
    reps = GOAL_REPS.get(goal, _default_reps)
    return sets, reps, rest
