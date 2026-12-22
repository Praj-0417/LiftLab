-- Conversion by hour of heaviest exposure, ranked within each arm.
-- Hours with under 100 users in an arm are flagged: their rates are mostly noise.
WITH by_hour AS (
    SELECT test_group, most_ads_hour,
           COUNT(*)            AS users,
           SUM(converted::INT)::BIGINT AS conversions,
           AVG(converted::INT) AS conversion_rate
    FROM campaign
    GROUP BY test_group, most_ads_hour
)
SELECT test_group, most_ads_hour, users, conversions, conversion_rate,
       RANK() OVER (PARTITION BY test_group ORDER BY conversion_rate DESC) AS rank_in_group,
       SUM(users) OVER (PARTITION BY test_group ORDER BY most_ads_hour)
           * 1.0 / SUM(users) OVER (PARTITION BY test_group)               AS cumulative_user_share,
       users < 100                                                         AS small_sample
FROM by_hour
ORDER BY test_group, most_ads_hour;
