# Unit tests for the Discover feed builder (_plugins/discover_feed.rb).
# Run: ruby _scripts/test_discover_feed.rb   (also runs in CI before deploy)
require "minitest/autorun"
require "date"
require "json"

unless defined?(Jekyll::Generator)
  module Jekyll
    class Generator
      def self.safe(*); end
      def self.priority(*); end
    end
  end
end
require_relative "../_plugins/discover_feed"

class DiscoverFeedTest < Minitest::Test
  ROOT = File.expand_path("..", __dir__)
  UPDATED = "2026-12-14T10:00:00Z"

  def config
    Discover.load_config(File.join(ROOT, "_data", "discover"))
  end

  # Every article path resolves to a page with a cover and a read time.
  def pages(cfg = config)
    cfg["articles"]["articles"].to_h do |a|
      [a["path"], { "title" => "Public title of #{a['id']}", "image" => "/assets/#{a['id']}.webp", "read_time" => "6 min read", "lang" => "en" }]
    end
  end

  def build(cfg = config, updated_at: UPDATED, pages: self.pages(cfg))
    Discover.build(cfg, pages: pages, updated_at: updated_at)
  end

  def article(cfg, id)
    cfg["articles"]["articles"].find { |a| a["id"] == id }
  end

  def assert_invalid(cfg, pattern, pages: self.pages(cfg))
    error = assert_raises(Discover::ConfigError) { build(cfg, pages: pages) }
    assert_match pattern, error.message
  end

  def test_the_real_configuration_builds
    feed = build
    assert_equal 1, feed["schemaVersion"]
    assert_match(/\A[0-9a-f]{12}\z/, feed["revision"])
    assert_equal 12, feed["articles"].size
    assert feed["articles"].all? { |a| a["url"].start_with?("https://productifyapp.org/") }
    assert feed["articles"].all? { |a| a["actionPlan"]["habits"].any? }
  end

  def test_output_is_deterministic
    assert_equal JSON.generate(build), JSON.generate(build)
  end

  def test_revision_follows_content_not_time
    assert_equal build["revision"], build(updated_at: "2030-01-01T00:00:00Z")["revision"]
    cfg = config
    article(cfg, "morning-routine")["title"] = "Own Your Morning"
    refute_equal build["revision"], build(cfg)["revision"]
  end

  def test_updated_at_is_passed_through_not_the_build_time
    assert_equal UPDATED, build["updatedAt"]
  end

  def test_disabled_article_disappears_everywhere
    cfg = config
    article(cfg, "bad-habits-list")["enabled"] = false
    feed = build(cfg)
    refute_includes feed["articles"].map { |a| a["id"] }, "bad-habits-list"
    refute feed["featured"]["scheduled"].any? { |s| s["articleId"] == "bad-habits-list" }
    refute feed["goals"].any? { |g| g["articleIds"].include?("bad-habits-list") }
    refute feed["articles"].any? { |a| a["relatedArticleIds"].include?("bad-habits-list") }
    refute feed["recommendations"].any? { |r| r["relatedArticleId"] == "bad-habits-list" }
    assert feed["recommendations"].any? { |r| r["id"] == "less-sugar" }, "the habit itself stays in the pool"
  end

  def test_goals_and_categories_without_articles_are_not_published
    cfg = config
    article(cfg, "evening-routine")["enabled"] = false
    feed = build(cfg)
    refute_includes feed["goals"].map { |g| g["id"] }, "sleep-better"
    assert_includes feed["categories"].map { |c| c["id"] }, "routines" # morning-routine still uses it
    article(cfg, "morning-routine")["enabled"] = false
    refute_includes build(cfg)["categories"].map { |c| c["id"] }, "routines"
  end

  def test_unknown_habit_is_rejected
    cfg = config
    article(cfg, "morning-routine")["action_plan"]["habits"] << { "id" => "drink_water" }
    assert_invalid cfg, /drink_water.*not in catalog\.yml/
  end

  def test_unit_must_match_the_app
    cfg = config
    article(cfg, "how-to-start-a-daily-habit")["action_plan"]["habits"][0]["unit"] = "minutes"
    assert_invalid cfg, /read is tracked in pages, not minutes/
  end

  def test_unknown_template_is_rejected
    cfg = config
    article(cfg, "morning-routine")["action_plan"]["template"] = "morning_routine"
    assert_invalid cfg, /template "morning_routine" is not in catalog\.yml/
  end

  def test_missing_page_is_rejected
    cfg = config
    existing = pages(cfg)
    article(cfg, "areas-of-life")["path"] = "/blog/no-such-post/"
    assert_invalid cfg, %r{no published page at /blog/no-such-post/}, pages: existing
  end

  def test_bad_featured_dates_are_rejected
    cfg = config
    cfg["featured"]["scheduled"] = [{ "article" => "morning-routine", "start" => Date.new(2027, 2, 1), "end" => Date.new(2027, 1, 1), "priority" => 1 }]
    assert_invalid cfg, /start is after end/
    cfg["featured"]["scheduled"] = [{ "article" => "morning-routine", "start" => "2027-02-30", "end" => "2027-03-01", "priority" => 1 }]
    assert_invalid cfg, /not a date like/
  end

  def test_duplicate_ids_and_unknown_references_are_rejected
    cfg = config
    cfg["articles"]["articles"] << article(cfg, "morning-routine").dup
    assert_invalid cfg, /"morning-routine" is used twice/
    cfg = config
    cfg["recommendations"]["recommendations"][0]["article"] = "no-such-article"
    assert_invalid cfg, /article "no-such-article" is not in articles\.yml/
  end

  def test_featured_selection_matches_the_documented_algorithm
    feed = build
    fallback = feed["featured"]["fallbackArticleIds"]
    assert_equal fallback[0], Discover.featured_article(feed, Date.new(2026, 12, 14))
    assert_equal fallback[0], Discover.featured_article(feed, Date.new(2026, 12, 20))
    assert_equal fallback[1], Discover.featured_article(feed, Date.new(2026, 12, 21))
    assert_equal "bad-habits-list", Discover.featured_article(feed, Date.new(2027, 1, 5))
    assert_equal fallback[-1], Discover.featured_article(feed, Date.new(2026, 12, 7)) # weeks before the anchor wrap around
  end

  def test_daily_pick_respects_availability
    feed = build
    june = (Date.new(2026, 6, 1)..Date.new(2026, 6, 30)).map { |d| Discover.daily_pick(feed, d) }
    refute_includes june, "dry-january"
    january = (Date.new(2027, 1, 1)..Date.new(2027, 1, 31)).map { |d| Discover.daily_pick(feed, d) }
    assert_includes january, "dry-january"
    assert_equal june.first, Discover.daily_pick(feed, Date.new(2026, 6, 1)), "same day, same pick"
  end
end
