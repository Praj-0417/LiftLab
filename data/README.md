# Data

**Marketing A/B Testing**, by faviovaz on Kaggle:
https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing

1. Download and unzip it.
2. Put `marketing_AB.csv` in `data/raw/`.

The raw file is not committed (`data/raw/` is in `.gitignore`). Check the licence on the Kaggle page before redistributing it.

| Column | Meaning |
|---|---|
| `user id` | Unique user |
| `test group` | `ad` (treatment) or `psa` (public service announcement, control) |
| `converted` | Whether the user converted |
| `total ads` | Impressions seen during the campaign |
| `most ads day` | Day of the week the user saw the most ads |
| `most ads hour` | Hour of the day (0-23) the user saw the most ads |
