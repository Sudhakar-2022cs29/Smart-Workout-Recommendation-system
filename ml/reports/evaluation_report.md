# SmartFit AI - Model Evaluation Report

- Generated: 2026-10-11T12:16:06.673447+00:00
- Dataset: `D:\smart\smart-workout-recommender\ml\dataset\smart_workout_raw_dataset.csv`
- Model version: 1.0.0

## Production model: exercise preference (P(rating >= 4))

- Samples: 10981  |  Positive rate: 0.636
- Selected model: **RandomForestClassifier**

### 5-fold GroupKFold (grouped by user_id) - generalization to new users

| Model | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) |
| --- | --- | --- | --- | --- |
| DummyClassifier | 0.636 | 0.318 | 0.500 | 0.389 |
| DecisionTreeClassifier | 0.757 | 0.739 | 0.732 | 0.734 |
| RandomForestClassifier | 0.771 | 0.753 | 0.746 | 0.749 |
| LogisticRegression | 0.688 | 0.678 | 0.691 | 0.678 |

### Held-out test set (GroupShuffleSplit 80/20 by user_id)

- Accuracy: 0.776
- Precision (macro): 0.758
- Recall (macro): 0.751
- F1 (macro): 0.754
- Confusion matrix (rows=true [neg, pos], cols=pred): [[524, 271], [221, 1181]]

### Top feature importances

| Feature | Importance |
| --- | --- |
| num__age | 0.1427 |
| cat__fitness_goal_general_fitness | 0.1029 |
| cat__fitness_goal_endurance | 0.0482 |
| cat__fitness_goal_muscle_gain | 0.0412 |
| cat__fitness_goal_mobility | 0.0359 |
| cat__injury_constraint_none | 0.0328 |
| cat__fitness_goal_fat_loss | 0.0327 |
| cat__injury_constraint_knee_pain | 0.0302 |
| cat__injury_constraint_back_pain | 0.0281 |
| cat__injury_constraint_shoulder_injury | 0.0266 |
| cat__bodyPart_upper legs | 0.0260 |
| cat__bodyPart_waist | 0.0256 |

## Documented experiment: profile -> bodyPart (NOT deployed)

- Classes: 10  |  Samples: 10981

| Model | Accuracy | F1 (macro) |
| --- | --- | --- |
| DummyClassifier | 0.213 | 0.035 |
| DecisionTreeClassifier | 0.175 | 0.090 |
| RandomForestClassifier | 0.177 | 0.086 |
| LogisticRegression | 0.058 | 0.056 |

**Verdict:** Random Forest does not beat the majority baseline -> no learnable profile->category signal. This model is intentionally NOT deployed.

## Known limitations

- The dataset is synthetic: profiles are statistically independent of body part.
- Recommendations are general fitness information, not medical advice.
- Confidence values are the model's predicted probability, not clinically calibrated.
- Ratings, not real-world outcomes, define 'success' for the preference model.