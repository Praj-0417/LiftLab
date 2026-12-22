-- Conversion by day of heaviest exposure: ranked within each arm, with the ad-minus-PSA gap.
WITH by_day AS (
    SELECT test_group, most_ads_day,
           COUNT(*)            AS users,
           SUM(converted::INT)::BIGINT AS conversions,
           AVG(converted::INT) AS conversion_rate
    FROM campaign
    GROUP BY test_group, most_ads_day
),
ranked AS (
    SELECT *,
           RANK() OVER (PARTITION BY test_group ORDER BY conversion_rate DESC) AS rank_in_group,
           conversion_rate - SUM(conversions) OVER (PARTITION BY test_group)
                             / SUM(users)     OVER (PARTITION BY test_group)   AS vs_group_avg
    FROM by_day
)
SELECT a.most_ads_day,
       a.users           AS ad_users,
       p.users           AS psa_users,
       a.conversion_rate AS ad_rate,
       p.conversion_rate AS psa_rate,
       a.conversion_rate - p.conversion_rate AS abs_lift,
       a.rank_in_group   AS ad_rank,
       p.rank_in_group   AS psa_rank,
       a.vs_group_avg    AS ad_vs_group_avg
FROM ranked a
JOIN ranked p ON a.most_ads_day = p.most_ads_day AND p.test_group = 'psa'
WHERE a.test_group = 'ad'
ORDER BY ad_rank;
