-- Typed view over the raw Kaggle CSV. Snake_case names; the unnamed index column is dropped.
-- Run from the repository root (the path is relative).
CREATE OR REPLACE TABLE campaign AS
SELECT
    CAST("user id"       AS BIGINT)  AS user_id,
    CAST("test group"    AS VARCHAR) AS test_group,      -- 'ad' = treatment, 'psa' = control
    CAST("converted"     AS BOOLEAN) AS converted,
    CAST("total ads"     AS INTEGER) AS total_ads,
    CAST("most ads day"  AS VARCHAR) AS most_ads_day,
    CAST("most ads hour" AS INTEGER) AS most_ads_hour
FROM read_csv_auto('data/raw/marketing_AB.csv', header = true);
