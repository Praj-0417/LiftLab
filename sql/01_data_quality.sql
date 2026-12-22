-- Row count, duplicate users, nulls and out-of-range values in one pass.
SELECT
    COUNT(*)                                                   AS n_rows,
    COUNT(DISTINCT user_id)                                    AS n_users,
    COUNT(*) - COUNT(DISTINCT user_id)                         AS duplicate_user_rows,
    COUNT(*) FILTER (WHERE user_id       IS NULL)              AS null_user_id,
    COUNT(*) FILTER (WHERE test_group    IS NULL)              AS null_test_group,
    COUNT(*) FILTER (WHERE converted     IS NULL)              AS null_converted,
    COUNT(*) FILTER (WHERE total_ads     IS NULL)              AS null_total_ads,
    COUNT(*) FILTER (WHERE most_ads_day  IS NULL)              AS null_most_ads_day,
    COUNT(*) FILTER (WHERE most_ads_hour IS NULL)              AS null_most_ads_hour,
    COUNT(*) FILTER (WHERE test_group NOT IN ('ad', 'psa'))    AS bad_group,
    COUNT(*) FILTER (WHERE most_ads_hour NOT BETWEEN 0 AND 23) AS bad_hour,
    COUNT(*) FILTER (WHERE total_ads < 1)                      AS bad_total_ads
FROM campaign;
