-- Primary metric by arm, plus each arm's share of traffic.
SELECT
    test_group,
    COUNT(*)                                            AS users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 4)  AS pct_of_users,
    SUM(converted::INT)::BIGINT AS conversions,
    AVG(converted::INT)                                 AS conversion_rate,
    AVG(total_ads)                                      AS mean_ads,
    MEDIAN(total_ads)                                   AS median_ads
FROM campaign
GROUP BY test_group
ORDER BY test_group;
