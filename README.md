<div align="center">

<img src=".github/social-preview.png" alt="Claude YouTube Analytics Skills: read your Studio exports honestly." width="100%">

# Claude YouTube Analytics Skills: CTR, Retention and Studio Exports

Claude Code skills for YouTube analytics.

**Channel reports · CTR and A/B tests · retention curves with timestamps · metadata checks · monetisation and disclosure rules · YouTube APIs**<br>
Give Claude your own YouTube Studio export. Get answers that survive a second look.

[![Stars](https://img.shields.io/github/stars/Viprasol-Tech/claude-youtube-analytics-skills?style=for-the-badge&logo=github&color=d9ae58)](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-25342f?style=for-the-badge)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude_Code-skills_%2B_plugin-d97757?style=for-the-badge)](https://code.claude.com/docs/en/skills)
[![Skills](https://img.shields.io/badge/skills-6-765820?style=for-the-badge)](#-whats-inside)
[![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/claude-youtube-analytics-skills/ci.yml?branch=main&style=for-the-badge&label=tests)](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills/actions/workflows/ci.yml)

[Quick start](#-quick-start) · [See it work](#-see-it-work) · [What's inside](#-whats-inside) · [2026 changes](#-what-changed-in-2026) · [Questions](#-questions-people-ask) · [Changelog](CHANGELOG.md)

</div>

---

## 💬 Just ask

Export a CSV from YouTube Studio, then talk to Claude Code normally.

```text
> Here is my Studio export. Which videos are really unusual for my channel?
> My CTR dropped from 6% to 5% this month. Are my thumbnails worse?
> Why do people leave this video? Here is the retention CSV and the captions.
> Thumbnail A has 5.1%, B has 5.9%. Is B better?
> Check this title, description and chapters before I upload.
> Can I monetise this AI-narrated series? I apply in February.
```

No API key, no login, no upload: the files stay on your computer.

## 🔎 See it work

**"My CTR dropped. Are my thumbnails worse?"** No. Every source got better; YouTube simply showed the
video to many more people on Home:

```text
$ python yt_studio.py mix traffic-before.csv traffic-after.csv
overall CTR 6.03% -> 4.94% (-1.08 points)
  from a different traffic mix:      -1.42 points
  from better or worse click rates:  +0.33 points

source                     share before   after  CTR before   after
Browse features                     35%     71%       3.70%   4.00%
YouTube search                      40%     14%       8.10%   8.60%
Suggested videos                    25%     15%       5.90%   6.10%

click-rate part with its 95% range: +0.10 to +0.57 points
the overall CTR and the click rates inside the sources moved in OPPOSITE directions: judge the thumbnails by the rows, not by the total
note: CTR usually falls when YouTube shows a video more widely, for example on Home. That is normal
```

**"Where do viewers leave?"** At the sponsor:

```text
$ python yt_retention.py show All.csv --duration 8:20 --views 5400 --srt captions.srt
8:20 video, 100 points, one every 5.0 s
5,400 views: 1 point of retention = 54 views
start 100% | after 0:30 (the intro) 64% | halfway 44% | end 35% | average 49%
the first 0:30 is not judged (every video loses viewers there); after it the usual loss is 0.26 points per 5.0 s

drops that stand out from the curve around them (viewers left or skipped ahead):
  2:40-2:50  -8.2 points (-7.6 beyond the curve around it)
      said from 2:32: So that is how you take the cutting. Before we go on, a word from today's sponsor.

rises that stand out from the curve around them (a part many rewatched or jumped to; it can also mean unclear):
  5:55-6:00  +3.1 points (+3.4 beyond the curve around it)
      said from 5:47: (no speech)

note: the curve says WHERE viewers left, not why. Watch those seconds, and compare with your own videos of the same length;
YouTube publishes no number for a 'good' retention
```

**"Which videos stand out?"** Only the ones outside this channel's own normal range:

```text
$ python yt_studio.py report "Table data.csv"
16 videos; columns used: Content, Video title, Video publish time, Duration, Thumbnail impressions, Thumbnail click-through rate (%), Engaged views, Views, Average view duration, Average percentage viewed (%)

Longer than 3 minutes: 16 videos; median engaged views 1,668, CTR 5.52% over 622,965 impressions, median view duration 3:30, median watched 39%
  most engaged views (a ranking, not a finding): I built a raised bed for $20 21,854 (13.1x the median); Five herbs that survive winter 2,812 (1.7x the median); Slug control without poison 2,319 (1.4x the median)
  ABOVE this channel's normal range: 1 of 16
  video                                      engaged views        CTR (95% range)  why
  I built a raised bed for $20                      21,854       8.1% (8.0%-8.2%)  engaged views high
  BELOW it: 2 of 16
  video                                      engaged views        CTR (95% range)  why
  Repotting a root-bound plant                          29      9.2% (6.1%-13.5%)  engaged views low
  The best soil mix I have used                      1,560       1.9% (1.8%-2.0%)  CTR low

1 videos have under 1,000 impressions: their CTR is mostly noise and is not judged

note: the cut-off is strict on purpose: a channel where nothing is unusual gets a flag here less than 1 time in 20
note: newer videos have had less time to collect views. 'Unusual' is a reason to look, not a cause
```

**"Is this ready to upload?"**

```text
$ python yt_meta_check.py --title "Grow TEN Basil Plants From ONE Pot!!" --description description.txt --tags "basil, grow basil, Basil, b" --duration 8:20
ok       title: 36 of 100 characters
warning  title: repeated !!; YouTube advises against it
ok       description: 142 of 5000 characters
error    chapters: the first one is 0:05; it must be 00:00
error    chapters: 'Taking the cutting' lasts 5 s; the minimum is 10 s
ok       hashtags: 2 (YouTube shows up to three, the ones it finds most engaging)
ok       tags: 26 of 500 characters
warning  tags: 'Basil' is a duplicate; YouTube drops it without telling you
warning  tags: 'b' is a single Latin character; YouTube drops it without telling you
2 errors, 3 warnings
```

<sub>Made-up channel in the exact format of real exports. The tools were tested on more than 20 real public exports.</sub>

## 📦 What's inside

| Skill | What it does |
| --- | --- |
| 📊 **`youtube-channel-report`** | Finds videos that are unusual **for your channel**, Shorts and long videos apart, with the uncertainty of every CTR. |
| 🖼️ **`youtube-ctr-tests`** | Is the difference real? Was it the thumbnail or the traffic? How long to test? And how YouTube's own A/B test picks a winner. |
| 📉 **`youtube-retention`** | Turns the retention curve into timestamps and the words spoken there, leaving out the normal decline and chance losses. |
| ✅ **`youtube-metadata-check`** | Title, description, chapters, hashtags and tags against the documented limits. |
| ⚖️ **`youtube-policy-check`** | Partner Program (and the 2027 change), AI and reused content, copyright, sponsors in the US, India and UK. |
| 🔌 **`youtube-data-api`** | Quota, uploads, OAuth, Analytics and the policies, including three ways to publish by accident. |

## 🗓️ What changed in 2026

Advice from 2025 is now wrong on all of these:

- **Views** count from the first frame since August and include TV co-viewers since 16 November. Use *Engaged views* for trends.
- The CSV column **Impressions** became **Thumbnail impressions**. Old scripts stop finding CTR.
- Thumbnails can be **50 MB**, 3840x2160 recommended.
- A/B tests cover **titles** as well, and pick the winner by **watch time share**.
- API uploads have their own quota of 100 a day, and unverified projects now publish **publicly by default**.
- Ad revenue for new applicants needs **8,000 hours or 20M Shorts views from 1 February 2027**.

Every fact links to YouTube Help, the API documentation or the regulator in the skill's `reference.md`,
checked 16 December 2026. What could not be confirmed is marked there.

## ⚡ Quick start

**Option A: Claude Code plugin (recommended)**

```bash
claude plugin marketplace add Viprasol-Tech/claude-youtube-analytics-skills
claude plugin install youtube-analyst@claude-youtube-analytics-skills
```

Skills are then available as `/youtube-analyst:<skill>` and load automatically
when your request matches.

Want every Viprasol plugin? Add the [Viprasol marketplace](https://github.com/Viprasol-Tech/claude-plugins) once:
`claude plugin marketplace add Viprasol-Tech/claude-plugins`, then
`claude plugin install <plugin>@viprasol`.

**Option B: the open `skills` installer** ([skills.sh](https://skills.sh), needs Node.js)

```bash
npx skills add Viprasol-Tech/claude-youtube-analytics-skills --agent claude-code
```

Choose all skills when it asks: some of them share a script.

**Option C: installer** (copies the skills to `~/.claude/skills`, replacing
any existing skills with the same names)

```bash
git clone https://github.com/Viprasol-Tech/claude-youtube-analytics-skills
cd claude-youtube-analytics-skills
bash install.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1   # Windows
```

The scripts need only Python 3.10+, make no network calls and never change anything on YouTube.

**Getting the export:** Studio > Insights > Advanced Mode > choose metrics > Export current view > CSV.
Use `Table data.csv` from the zip. Set Studio to English first.

## 🎬 The whole workflow

Edit the video with [claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills),
clean the sound with [claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills),
then learn from the result with this pack.

## ❓ Questions people ask

### Why did my YouTube CTR drop when my thumbnails did not change?

Often because the impressions came from somewhere else. Home (Browse) normally has a lower click-through rate than Search, so a video that breaks out on Home loses total CTR while doing better everywhere. Export the Traffic source view for two periods of equal length and judge the thumbnail by the rows, not by the total.
[More on this](plugins/youtube-analyst/skills/youtube-ctr-tests/SKILL.md)

### Does YouTube's A/B test pick the thumbnail with the best click-through rate?

No. YouTube's A/B test picks the winner by watch time share, not by CTR, so a thumbnail that gets more clicks and shorter views can lose. The test compares up to 3 titles, thumbnails or combinations for up to 2 weeks, as of December 2026. It is not available for Shorts, made-for-kids, mature or private videos.
[More on this](plugins/youtube-analyst/skills/youtube-ctr-tests/SKILL.md)

### What are the YouTube Partner Program requirements from 1 February 2027?

From 1 February 2027, new applicants for ad and Premium revenue need 1,000 subscribers and 8,000 watch hours or 20M Shorts views, up from 4,000 hours or 10M. Members must accept new terms by 31 January 2027. YouTube's main eligibility page still shows the old numbers, as of December 2026.
[More on this](plugins/youtube-analyst/skills/youtube-policy-check/SKILL.md)

### Why did YouTube API videos.update delete my video description and tags?

The `videos.update` call clears whatever you leave out. Sending a `snippet` with only a new title deletes the description and tags. Read the video first, change the field, then send the whole snippet back. The same trap applies to `status`, where omitted fields reset `embeddable` and `publicStatsViewable` to false.
[More on this](plugins/youtube-analyst/skills/youtube-data-api/SKILL.md)

Answers come from the linked skills, checked in November and December 2026. Rules, fees and limits change, so confirm one before you rely on it.

## 🗂️ Repository layout

```text
.claude-plugin/marketplace.json          marketplace manifest
plugins/youtube-analyst/
  .claude-plugin/plugin.json             plugin manifest
  skills/<skill>/SKILL.md                one folder per skill
  skills/<skill>/reference.md            sources
  skills/youtube-channel-report/scripts/yt_studio.py
  skills/youtube-retention/scripts/yt_retention.py
  skills/youtube-metadata-check/scripts/yt_meta_check.py
tests/validate_repo.py                   CI: manifests, frontmatter, links, scripts
```

## ⚠️ Limits (honest)

An export shows what happened, not why. The tools find what deserves a look; only a controlled test shows
cause. No growth promises, no made-up scores, no scraping. Policy notes are general information, not legal advice.
Not affiliated with YouTube or Google; YouTube is a trademark of Google LLC.

## 🤝 Contributing

Most useful: an export header the tools do not read (header line only, never real data), and corrections with a
link to YouTube Help. See [CONTRIBUTING.md](CONTRIBUTING.md) and run `python tests/validate_repo.py` before
opening a PR. More free Claude Code packs from Viprasol:
[claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills) ·
[claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills) ·
[claude-mt5-skills](https://github.com/Viprasol-Tech/claude-mt5-skills) ·
[claude-trading-risk-skills](https://github.com/Viprasol-Tech/claude-trading-risk-skills) ·
[claude-execution-tca-skills](https://github.com/Viprasol-Tech/claude-execution-tca-skills) ·
[claude-backtesting-skills](https://github.com/Viprasol-Tech/claude-backtesting-skills) ·
[claude-prop-firm-skills](https://github.com/Viprasol-Tech/claude-prop-firm-skills) ·
[claude-trading-skills](https://github.com/Viprasol-Tech/claude-trading-skills) ·
[claude-ml-trading-skills](https://github.com/Viprasol-Tech/claude-ml-trading-skills) ·
[claude-market-data-skills](https://github.com/Viprasol-Tech/claude-market-data-skills) ·
[claude-options-trading-skills](https://github.com/Viprasol-Tech/claude-options-trading-skills) ·
[claude-ai-trading-agent-skills](https://github.com/Viprasol-Tech/claude-ai-trading-agent-skills) ·
[claude-broker-api-skills](https://github.com/Viprasol-Tech/claude-broker-api-skills) ·
[claude-crypto-bot-skills](https://github.com/Viprasol-Tech/claude-crypto-bot-skills) ·
[claude-freqtrade-skills](https://github.com/Viprasol-Tech/claude-freqtrade-skills) ·
[claude-tradingview-automation-skills](https://github.com/Viprasol-Tech/claude-tradingview-automation-skills) ·
[claude-prediction-market-skills](https://github.com/Viprasol-Tech/claude-prediction-market-skills) ·
[claude-fintech-skills](https://github.com/Viprasol-Tech/claude-fintech-skills) ·
[claude-india-stack-skills](https://github.com/Viprasol-Tech/claude-india-stack-skills) ·
[claude-voice-agent-skills](https://github.com/Viprasol-Tech/claude-voice-agent-skills) ·
[claude-telegram-bot-skills](https://github.com/Viprasol-Tech/claude-telegram-bot-skills) ·
[claude-whatsapp-business-skills](https://github.com/Viprasol-Tech/claude-whatsapp-business-skills) ·
[claude-discord-bot-skills](https://github.com/Viprasol-Tech/claude-discord-bot-skills).

## 📬 Contact — Viprasol Tech Private Limited

Need a creator dashboard, a YouTube API integration or automated reports? We build them.

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) © 2026 Viprasol Tech Private Limited
