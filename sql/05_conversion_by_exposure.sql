-- Exposure cohorts: users bucketed by total ads seen, by arm.
-- total_ads is measured AFTER assignment, so this is descriptive (see notebook 01).
WITH bucketed AS (
    SELECT *,
           CASE WHEN total_ads <= 10  THEN '1-10'
                WHEN total_ads <= 50  THEN '11-50'
                WHEN total_ads <= 100 THEN '51-100'
                ELSE '101+' END AS exposure_bucket,
           CASE WHEN total_ads <= 10  THEN 1
                WHEN total_ads <= 50  THEN 2
                WHEN total_ads <= 100 THEN 3
                ELSE 4 END      AS bucket_order
    FROM campaign
)
SELECT exposure_bucket, test_group,
       COUNT(*)            AS users,
       COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY test_group) AS share_of_arm,
       SUM(converted::INT)::BIGINT AS conversions,
       AVG(converted::INT) AS conversion_rate,
       AVG(total_ads)      AS mean_ads
FROM bucketed
GROUP BY exposure_bucket, bucket_order, test_group
ORDER BY bucket_order, test_group;
