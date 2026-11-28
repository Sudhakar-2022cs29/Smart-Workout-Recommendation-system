# SmartFit AI - Dataset Inspection Report

Source: `D:\smart\smart-workout-recommender\ml\dataset\smart_workout_raw_dataset.csv`

- Rows: **11165**
- Columns: **17**
- Unique users: **500**
- Unique exercises: **1327**
- Fully duplicated rows: **105**
- Duplicated (user, exercise) pairs: **165**

## Columns

| Column | dtype | non-null | unique |
| --- | --- | --- | --- |
| user_id | str | 11165 | 500 |
| user_name | str | 11165 | 500 |
| persona | str | 11165 | 3 |
| age | float64 | 10826 | 48 |
| fitness_goal | str | 11165 | 20 |
| experience_level | str | 11165 | 12 |
| injury_constraint | str | 10944 | 4 |
| exercise_id | int64 | 11165 | 1327 |
| exercise_name | str | 11165 | 1322 |
| bodyPart | str | 11165 | 37 |
| equipment | str | 10947 | 81 |
| target_muscle | str | 10999 | 19 |
| rating | float64 | 11165 | 21 |
| bodyPart_icon | str | 11165 | 9 |
| equipment_icon | str | 11165 | 14 |
| persona_icon | str | 11165 | 3 |
| injury_icon | str | 11165 | 4 |

## Age sanity

- range: -5.0 .. 999.0 (mean 38.2)
- invalid (<5): 7, invalid (>100): 8
- missing: 339

## Rating sanity

- range: -1.4 .. 6.3 (mean 3.81)
- values outside the 1-5 scale: 20

## Preference target distribution

- positive (rating >= 4.0): 7100
- negative: 4045
- base rate: 0.637

## Association tests

- **chi2_fitness_goal_vs_bodyPart**: chi2=33.228811180938834, p_value=0.6010950574795437, dof=36
  - no statistically significant association (p > 0.05)
- **chi2_injury_vs_bodyPart**: chi2=16.23910660970951, p_value=0.9482355481066237, dof=27
- **anova_rating_vs_bodyPart**: F=58.39834060074285, p_value=6.6315580815732344e-105
  - rating differs significantly across categories

## Conclusion

The dataset is a synthetic user-exercise interaction log. User profile features are statistically independent from the exercise body part, so a profile->category classifier cannot beat the majority baseline. The rating column carries learnable structure tied to exercise attributes, so the production model predicts exercise preference (P(rating>=4)).