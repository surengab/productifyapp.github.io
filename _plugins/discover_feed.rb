# frozen_string_literal: true

# Builds /api/v1/discover.json, the content feed of the iOS app's Discover tab,
# from the files in _data/discover/ (editor guide: _data/discover/README.md,
# contract: DISCOVER.md). Article titles in the app, goals, the featured
# rotation and the Daily Pick pool all live there; the articles are only read
# (URL, cover image, read time), never changed, so Discover can't move an
# article's git date.
#
# GitHub Pages' branch build skips this plugin and publishes the plain Liquid
# version, api/v1/discover.json. Where this plugin runs (GitHub Actions) it
# replaces that page with the same feed, adding what Liquid can't: config
# validation (an invalid configuration stops the build with a list of what to
# fix), a content-hash revision and the git updatedAt.
# DISCOVER_DISABLED=1 skips the plugin, leaving the Liquid version (CI builds
# the site that way too, then checks pages, sitemap and feed come out the same).
require "date"
require "digest"
require "json"
require "open3"
require "time"
require "yaml"

module Discover
  class ConfigError < StandardError; end

  SCHEMA_VERSION = 1
  ORIGIN = "https://productifyapp.org"
  LANGUAGES = %w[en].freeze
  DIFFICULTIES = %w[beginner intermediate advanced].freeze
  FREQUENCIES = %w[daily weekly monthly].freeze
  FILES = %w[articles categories goals featured recommendations catalog].freeze
  ID = /\A[a-z0-9]+(?:-[a-z0-9]+)*\z/.freeze
  HABIT_ID = /\A[a-z0-9_]+\z/.freeze

  module_function

  def load_config(dir)
    FILES.to_h do |name|
      path = File.join(dir, "#{name}.yml")
      raise ConfigError, "_data/discover/#{name}.yml is missing" unless File.exist?(path)

      [name, YAML.safe_load(File.read(path), permitted_classes: [Date]) || {}]
    rescue Psych::SyntaxError => e
      raise ConfigError, "_data/discover/#{name}.yml: #{e.message}"
    end
  end

  # pages: { "/guides/x/" => { "title", "image", "image_small", "read_time", "lang" } }
  # file_exists: ->(site_path) { true/false } for cover images.
  # Returns the feed as a Hash; raises ConfigError listing every problem.
  def build(config, pages:, updated_at:, file_exists: ->(_) { true })
    v = Validator.new
    catalog = config["catalog"]
    habits = catalog["habits"] || {}
    templates = Array(catalog["templates"])
    categories = list(config["categories"], "categories")
    goals = list(config["goals"], "goals")
    articles = list(config["articles"], "articles")
    recommendations = list(config["recommendations"], "recommendations")
    featured = config["featured"]

    category_ids = v.unique_ids(categories, "categories.yml")
    goal_ids = v.unique_ids(goals, "goals.yml")
    article_ids = v.unique_ids(articles, "articles.yml")
    v.unique_ids(recommendations, "recommendations.yml")

    categories.each do |c|
      where = "categories.yml #{c['id']}"
      v.text(c, "title", where, max: 24)
      v.integer(c, "priority", where)
    end
    goals.each do |g|
      where = "goals.yml #{g['id']}"
      v.text(g, "title", where, max: 32)
      v.text(g, "description", where, max: 100)
      v.text(g, "icon", where, max: 40)
      v.integer(g, "priority", where)
    end

    paths = {}
    built = articles.filter_map do |a|
      where = "articles.yml #{a['id']}"
      v.check(%w[true false].include?(a["enabled"].to_s), "#{where}: enabled must be true or false")
      v.text(a, "title", where, max: 40)
      v.text(a, "description", where, max: 140)
      v.check(category_ids.include?(a["category"]), "#{where}: category #{a['category'].inspect} is not in categories.yml")
      v.check(Array(a["goals"]).any?, "#{where}: list at least one goal")
      Array(a["goals"]).each { |g| v.check(goal_ids.include?(g), "#{where}: goal #{g.inspect} is not in goals.yml") }
      v.integer(a, "priority", where)
      v.check(DIFFICULTIES.include?(a["difficulty"]), "#{where}: difficulty must be one of #{DIFFICULTIES.join(', ')}")
      v.check(a["daily_minutes"].is_a?(Integer) && a["daily_minutes"].between?(1, 240), "#{where}: daily_minutes must be 1-240")
      Array(a["related"]).each do |r|
        v.check(article_ids.include?(r) && r != a["id"], "#{where}: related #{r.inspect} is not another article in articles.yml")
      end
      if a["min_app_version"]
        v.check(a["min_app_version"].to_s.match?(/\A\d+(\.\d+){0,2}\z/), "#{where}: min_app_version must look like 5.36 or 5.36.1")
      end

      path = a["path"].to_s
      v.check(!paths.key?(path), "#{where}: path #{path} is also used by #{paths[path]}")
      paths[path] = a["id"]
      page = pages[path]
      unless page
        v.error("#{where}: no published page at #{path} (use the URL path, e.g. /guides/how-to-start-a-daily-habit/)")
        next
      end
      language = page["lang"] || "en"
      v.check(LANGUAGES.include?(language), "#{where}: language #{language} is not supported (#{LANGUAGES.join(', ')})")
      image = a["image"] || page["image"]
      v.check(image.to_s.start_with?("/") && file_exists.call(image), "#{where}: cover image #{image.inspect} not found")
      thumbnail = page["image_small"] if a["image"].nil? && page["image_small"] && file_exists.call(page["image_small"])
      minutes = a["reading_minutes"] || page["read_time"].to_s[/\d+/]&.to_i
      v.check(minutes.is_a?(Integer) && minutes.positive?, "#{where}: the article has no read_time; set reading_minutes")

      plan = a["action_plan"] || {}
      plan_where = "#{where} action_plan"
      v.text(plan, "title", plan_where, max: 40)
      v.text(plan, "description", plan_where, max: 100)
      v.check(Array(plan["habits"]).any?, "#{plan_where}: list at least one habit")
      plan_habits = Array(plan["habits"]).map do |h|
        habit(v, h, habits, plan_where, "id")
      end
      if plan["template"]
        v.check(templates.include?(plan["template"]), "#{plan_where}: template #{plan['template'].inspect} is not in catalog.yml")
      end

      {
        "enabled" => a["enabled"] == true,
        "goals" => Array(a["goals"]),
        "feed" => compact(
          "id" => a["id"],
          "url" => ORIGIN + path,
          "title" => a["title"],
          "description" => a["description"],
          "articleTitle" => page["title"],
          "category" => a["category"],
          "goalIds" => Array(a["goals"]),
          "priority" => a["priority"],
          "difficulty" => a["difficulty"],
          "dailyCommitmentMinutes" => a["daily_minutes"],
          "readingTimeMinutes" => minutes,
          "imageUrl" => ORIGIN + image.to_s,
          "thumbnailUrl" => ORIGIN + (thumbnail || image).to_s,
          "language" => language,
          "minAppVersion" => a["min_app_version"]&.to_s,
          "relatedArticleIds" => Array(a["related"]),
          "actionPlan" => compact(
            "id" => a["id"],
            "title" => plan["title"],
            "description" => plan["description"],
            "habits" => plan_habits,
            "templateId" => plan["template"]
          )
        )
      }
    end

    enabled = built.select { |a| a["enabled"] }
    enabled_ids = enabled.map { |a| a["feed"]["id"] }
    v.check(enabled.any?, "articles.yml: enable at least one article")

    recs = recommendations.map do |r|
      where = "recommendations.yml #{r['id']}"
      v.text(r, "title", where, max: 40)
      v.text(r, "description", where, max: 100)
      v.check(DIFFICULTIES.include?(r["difficulty"]), "#{where}: difficulty must be one of #{DIFFICULTIES.join(', ')}")
      v.integer(r, "priority", where)
      Array(r["goals"]).each { |g| v.check(goal_ids.include?(g), "#{where}: goal #{g.inspect} is not in goals.yml") }
      v.check(r["article"].nil? || article_ids.include?(r["article"]), "#{where}: article #{r['article'].inspect} is not in articles.yml")
      from = v.date(r["available_from"], "#{where} available_from") if r["available_from"]
      to = v.date(r["available_until"], "#{where} available_until") if r["available_until"]
      v.check(!(from && to) || from <= to, "#{where}: available_from is after available_until")
      { "goals" => Array(r["goals"]), "habit" => r["habit"], "article" => r["article"], "raw" => r,
        "habit_feed" => habit(v, r, habits, where, "habit"), "from" => from, "to" => to }
    end

    rotation = featured["rotation"] || {}
    v.check(rotation["mode"] == "weekly", "featured.yml: rotation mode must be weekly")
    v.check(rotation["timezone"] == "UTC", "featured.yml: rotation timezone must be UTC")
    anchor = v.date(rotation["anchor_date"], "featured.yml anchor_date")
    v.check(anchor.nil? || anchor.monday?, "featured.yml: anchor_date must be a Monday")
    scheduled = Array(featured["scheduled"]).map do |s|
      where = "featured.yml scheduled #{s['article']}"
      v.check(article_ids.include?(s["article"]), "#{where}: not an article in articles.yml")
      start = v.date(s["start"], "#{where} start")
      finish = v.date(s["end"], "#{where} end")
      v.check(!(start && finish) || start <= finish, "#{where}: start is after end")
      v.integer(s, "priority", where)
      s.merge("start" => start, "end" => finish)
    end
    fallback = Array(featured["fallback"])
    fallback.each { |id| v.check(article_ids.include?(id), "featured.yml fallback: #{id.inspect} is not in articles.yml") }
    v.check((fallback & enabled_ids).any?, "featured.yml: fallback needs at least one enabled article")

    v.raise_if_any

    # Only what an enabled article supports is published. Every recommendation
    # stays in the pool; one whose article is disabled only loses that link.
    published_goals = goals.select { |g| enabled.any? { |a| a["goals"].include?(g["id"]) } }
    published_goal_ids = published_goals.map { |g| g["id"] }
    feed_recs = recs.map do |r|
      compact(
        "id" => r["raw"]["id"],
        "title" => r["raw"]["title"],
        "description" => r["raw"]["description"],
        "goalIds" => r["goals"] & published_goal_ids,
        "difficulty" => r["raw"]["difficulty"],
        "relatedArticleId" => (r["article"] if enabled_ids.include?(r["article"])),
        "priority" => r["raw"]["priority"],
        "availableFrom" => r["from"]&.iso8601,
        "availableUntil" => r["to"]&.iso8601
      ).merge(r["habit_feed"])
    end

    content = {
      "schemaVersion" => SCHEMA_VERSION,
      "language" => "en",
      "availableLanguages" => LANGUAGES,
      "featured" => {
        "rotation" => { "mode" => "weekly", "timezone" => "UTC", "anchorDate" => anchor.iso8601 },
        "scheduled" => scheduled.select { |s| enabled_ids.include?(s["article"]) }.map do |s|
          { "articleId" => s["article"], "startDate" => s["start"].iso8601, "endDate" => s["end"].iso8601, "priority" => s["priority"] }
        end,
        "fallbackArticleIds" => fallback & enabled_ids
      },
      "categories" => sorted(categories.select { |c| enabled.any? { |a| a["feed"]["category"] == c["id"] } })
        .map { |c| { "id" => c["id"], "title" => c["title"], "priority" => c["priority"] } },
      "goals" => sorted(published_goals).map do |g|
        members = sorted_articles(enabled.select { |a| a["goals"].include?(g["id"]) })
        habit_ids = members.flat_map { |a| a["feed"]["actionPlan"]["habits"].map { |h| h["habitId"] } } +
                    recs.select { |r| r["goals"].include?(g["id"]) }.map { |r| r["habit"] }
        compact(
          "id" => g["id"],
          "title" => g["title"],
          "description" => g["description"],
          "icon" => g["icon"],
          "priority" => g["priority"],
          "articleIds" => members.map { |a| a["feed"]["id"] },
          "habitIds" => habit_ids.uniq,
          "templateIds" => members.filter_map { |a| a["feed"]["actionPlan"]["templateId"] }.uniq
        )
      end,
      "articles" => sorted_articles(enabled).map do |a|
        a["feed"].merge("relatedArticleIds" => a["feed"]["relatedArticleIds"] & enabled_ids)
      end,
      "recommendations" => feed_recs.sort_by.with_index { |r, i| [-r["priority"], i] }
    }
    { "schemaVersion" => SCHEMA_VERSION, "revision" => revision(content), "updatedAt" => updated_at }
      .merge(content.reject { |k, _| k == "schemaVersion" })
  end

  # Content hash: changes exactly when something the app shows changes.
  def revision(content)
    Digest::SHA256.hexdigest(JSON.generate(content))[0, 12]
  end

  # Last commit that touched _data/discover/ (UTC), so the timestamp moves with the
  # Discover configuration only, never with the build or with article edits.
  def updated_at(dir, repo)
    out, status = Open3.capture2("git", "log", "-1", "--format=%cI", "--", dir, chdir: repo)
    time = status.success? && !out.strip.empty? ? Time.parse(out.strip) : Dir[File.join(dir, "*")].map { |f| File.mtime(f) }.max
    time.utc.strftime("%Y-%m-%dT%H:%M:%SZ")
  rescue StandardError
    Dir[File.join(dir, "*")].map { |f| File.mtime(f) }.max.utc.strftime("%Y-%m-%dT%H:%M:%SZ")
  end

  # Reference implementation of the selection the app runs on the device each day.
  def featured_article(feed, date)
    active = feed["featured"]["scheduled"].each_with_index.select do |s, _|
      Date.parse(s["startDate"]) <= date && date <= Date.parse(s["endDate"])
    end
    unless active.empty?
      return active.min_by { |s, i| [-s["priority"], Date.parse(s["startDate"]), i] }.first["articleId"]
    end
    pool = feed["featured"]["fallbackArticleIds"]
    return nil if pool.empty?

    week = ((date - Date.parse(feed["featured"]["rotation"]["anchorDate"])).to_i / 7.0).floor
    pool[week % pool.size]
  end

  def daily_pick(feed, date)
    pool = feed["recommendations"].select do |r|
      (r["availableFrom"].nil? || Date.parse(r["availableFrom"]) <= date) &&
        (r["availableUntil"].nil? || date <= Date.parse(r["availableUntil"]))
    end
    return nil if pool.empty?

    pool[(date - Date.new(1970, 1, 1)).to_i % pool.size]["id"]
  end

  def habit(v, h, habits, where, key)
    id = h[key].to_s
    unit = habits[id]
    v.check(id.match?(HABIT_ID) && unit, "#{where}: habit #{id.inspect} is not in catalog.yml")
    v.check(h["unit"].nil? || h["unit"] == unit, "#{where}: #{id} is tracked in #{unit}, not #{h['unit']}")
    v.check(h["target"].nil? || (h["target"].is_a?(Numeric) && h["target"].positive?), "#{where}: #{id} target must be a positive number")
    v.check(h["frequency"].nil? || FREQUENCIES.include?(h["frequency"]), "#{where}: #{id} frequency must be one of #{FREQUENCIES.join(', ')}")
    compact(
      "habitId" => id,
      "suggestedTarget" => number(h["target"]),
      "unit" => (unit if h["target"]),
      "frequency" => h["frequency"] || "daily"
    )
  end

  def list(file, key)
    Array((file || {})[key])
  end

  def sorted(items)
    items.each_with_index.sort_by { |x, i| [-x["priority"].to_i, i] }.map(&:first)
  end

  def sorted_articles(items)
    items.each_with_index.sort_by { |a, i| [-a["feed"]["priority"].to_i, i] }.map(&:first)
  end

  def number(value)
    value.is_a?(Float) && value == value.floor ? value.to_i : value
  end

  def compact(hash)
    hash.reject { |_, value| value.nil? }
  end

  class Validator
    def initialize
      @errors = []
    end

    def error(message)
      @errors << message
    end

    def check(condition, message)
      error(message) unless condition
    end

    def text(hash, key, where, max:)
      value = hash[key]
      check(value.is_a?(String) && !value.strip.empty?, "#{where}: #{key} is required")
      check(value.to_s.length <= max, "#{where}: #{key} is longer than #{max} characters")
    end

    def integer(hash, key, where)
      check(hash[key].is_a?(Integer), "#{where}: #{key} must be a whole number")
    end

    def date(value, where)
      return value if value.is_a?(Date)

      Date.strptime(value.to_s, "%Y-%m-%d")
    rescue ArgumentError
      error("#{where}: #{value.inspect} is not a date like 2027-01-31")
      nil
    end

    def unique_ids(items, file)
      ids = items.map { |item| item["id"] }
      ids.each_with_index do |id, i|
        check(id.is_a?(String) && id.match?(ID), "#{file}: #{id.inspect} is not a valid id (lowercase words joined by -)")
        check(ids.index(id) == i, "#{file}: #{id.inspect} is used twice")
      end
      ids
    end

    def raise_if_any
      raise ConfigError, "\n  - " + @errors.uniq.join("\n  - ") unless @errors.empty?
    end
  end
end

module Jekyll
  class DiscoverFeedGenerator < Generator
    safe true
    priority :lowest

    def generate(site)
      return if ENV["DISCOVER_DISABLED"] == "1"

      dir = File.join(site.source, "_data", "discover")
      return unless Dir.exist?(dir)

      pages = (site.documents + site.pages).each_with_object({}) do |page, index|
        data = page.data
        next if data["title"].nil? || data["layout"] == "redirect" || data["published"] == false

        index[page.url] = {
          "title" => data["title"], "image" => data["image"], "image_small" => data["image_small"],
          "read_time" => data["read_time"], "lang" => data["lang"] || site.config["lang"]
        }
      end
      feed = Discover.build(
        Discover.load_config(dir),
        pages: pages,
        updated_at: Discover.updated_at(dir, site.source),
        file_exists: ->(path) { File.file?(File.join(site.source, path)) }
      )
      page = PageWithoutAFile.new(site, site.source, "api/v1", "discover.json")
      page.content = "#{JSON.pretty_generate(feed)}\n"
      page.data.merge!("layout" => nil, "sitemap" => false, "render_with_liquid" => false)
      site.pages.reject! { |p| p.url == page.url } # the Liquid version
      site.pages << page
    rescue Discover::ConfigError => e
      raise Errors::FatalException, "Discover configuration is invalid:#{e.message}"
    end
  end
end
