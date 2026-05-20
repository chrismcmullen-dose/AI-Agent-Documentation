-- =============================================================================
-- VIEW: v_post_purchase_survey_categorized
-- Dataset: dosedaily-prod.fct_surveys
-- Updated: 2026-05-14
-- Updated by: Chris McMullen (chris.mcmullen@dosedaily.co)
-- Changes:
--   - Added 'ai recommendation' category (matches ai recommendation, ai tool, chatgpt)
--   - Moved 'retail' match before comma check to prevent false multi-select flag
--     on 'retail (sprouts, vitamin shoppe, etc)'
-- =============================================================================

CREATE OR REPLACE VIEW `dosedaily-prod.fct_surveys.v_post_purchase_survey_categorized` AS
WITH combined AS (
  SELECT email, shopify_customer_id AS customer_id, submitted_at AS response_date,
         how_did_you_hear_about_us AS hdyhau_raw,
         which_podcast, which_influencer, which_newsletter,
         desired_results, desired_results_other,
         gender, age_bracket, health_issues, health_issues_other,
         motivation, motivation_other, survey_source
  FROM `dosedaily-prod.fct_surveys.v_post_purchase_survey_kno`
  WHERE email IS NOT NULL
  UNION ALL
  SELECT email, shopify_customer_id, submitted_at,
         how_did_you_hear_about_us, which_podcast, which_influencer, which_newsletter,
         desired_results, desired_results_other,
         gender, age_bracket, health_issues, health_issues_other,
         motivation, motivation_other, survey_source
  FROM `dosedaily-prod.fct_surveys.v_post_purchase_survey_fairing`
  WHERE email IS NOT NULL
)
SELECT
  customer_id, email, response_date, survey_source,
  hdyhau_raw AS hdyhau_raw_response,
  CASE
    WHEN hdyhau_raw IS NULL OR TRIM(hdyhau_raw) = '' THEN NULL
    WHEN LOWER(TRIM(hdyhau_raw)) LIKE '%ai %' OR LOWER(TRIM(hdyhau_raw)) LIKE '%chatgpt%' THEN 'ai recommendation'
    WHEN LOWER(TRIM(hdyhau_raw)) LIKE 'retail%' OR LOWER(TRIM(hdyhau_raw)) = 'saw it in a store' THEN 'retail'
    WHEN REGEXP_CONTAINS(hdyhau_raw, ',') THEN 'chose multiple responses'
    WHEN LOWER(TRIM(hdyhau_raw)) IN ('facebook', 'instagram') THEN 'meta'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'google' THEN 'google'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'youtube' THEN 'youtube'
    WHEN LOWER(TRIM(hdyhau_raw)) IN ('friend of family member','friend or family member') THEN 'friend or family member'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'mobile app game' THEN 'mobile app game'
    WHEN LOWER(TRIM(hdyhau_raw)) IN ('tv commercial','television segment') THEN 'tv commercial'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'podcast' THEN 'podcast'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'tiktok' THEN 'tiktok'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'email' THEN 'email'
    WHEN LOWER(TRIM(hdyhau_raw)) IN ('influencer / celebrity endorsement','influencer') THEN 'influencer'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'twitter or x' THEN 'twitter or x'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'snapchat' THEN 'snapchat'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'pinterest' THEN 'pinterest'
    WHEN LOWER(TRIM(hdyhau_raw)) IN ('doctor referral','doctor') THEN 'doctor'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'reddit' THEN 'reddit'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'apple news' THEN 'apple news'
    WHEN LOWER(TRIM(hdyhau_raw)) = 'sponsored newsletter' THEN 'sponsored newsletter'
    ELSE 'other'
  END AS hdyhau_category,
  CASE WHEN REGEXP_CONTAINS(COALESCE(hdyhau_raw,''),',') THEN TRUE ELSE FALSE END AS hdyhau_is_multi_choice,

  age_bracket AS age_bracket_raw_response,
  CASE
    WHEN age_bracket IS NULL OR TRIM(age_bracket) = '' THEN NULL
    WHEN REGEXP_CONTAINS(age_bracket, ',') THEN 'chose multiple responses'
    WHEN age_bracket = '65' THEN '65+'
    ELSE age_bracket
  END AS age_bracket,
  CASE WHEN REGEXP_CONTAINS(COALESCE(age_bracket,''),',') THEN TRUE ELSE FALSE END AS age_bracket_is_multi_choice,

  gender AS gender_raw_response,
  CASE
    WHEN gender IS NULL OR TRIM(gender) = '' THEN NULL
    WHEN REGEXP_CONTAINS(gender, ',') THEN 'chose multiple responses'
    ELSE gender
  END AS gender,
  CASE WHEN REGEXP_CONTAINS(COALESCE(gender,''),',') THEN TRUE ELSE FALSE END AS gender_is_multi_choice,

  desired_results AS desired_results_raw_response,
  desired_results,
  desired_results_other,
  CASE WHEN REGEXP_CONTAINS(COALESCE(desired_results,''),',') THEN TRUE ELSE FALSE END AS desired_results_is_multi_choice,

  health_issues AS health_issues_raw_response,
  health_issues,
  health_issues_other,
  CASE WHEN REGEXP_CONTAINS(COALESCE(health_issues,''),',') THEN TRUE ELSE FALSE END AS health_issues_is_multi_choice,

  motivation AS motivation_raw_response,
  motivation,
  motivation_other,
  CASE WHEN REGEXP_CONTAINS(COALESCE(motivation,''),',') THEN TRUE ELSE FALSE END AS motivation_is_multi_choice,

  which_podcast AS podcast_raw_response,
  which_podcast AS podcast,
  CASE WHEN REGEXP_CONTAINS(COALESCE(which_podcast,''),',') THEN TRUE ELSE FALSE END AS podcast_is_multi_choice,

  which_influencer AS influencer_raw_response,
  which_influencer AS influencer,
  CASE WHEN REGEXP_CONTAINS(COALESCE(which_influencer,''),',') THEN TRUE ELSE FALSE END AS influencer_is_multi_choice,

  which_newsletter AS newsletter_raw_response,
  which_newsletter AS newsletter,
  CASE WHEN REGEXP_CONTAINS(COALESCE(which_newsletter,''),',') THEN TRUE ELSE FALSE END AS newsletter_is_multi_choice
FROM combined
;
