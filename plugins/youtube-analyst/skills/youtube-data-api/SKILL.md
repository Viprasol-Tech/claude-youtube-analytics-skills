---
name: youtube-data-api
description: Build with the YouTube Data API v3 and Analytics API without surprises - quota as of 2026 (100 uploads and 100 searches a day in their own buckets, 10,000 units for the rest), uploads that are public by default now that unverified projects are no longer locked private, videos.update wiping fields you leave out, resumable uploads, OAuth scopes and 7-day tokens in testing mode, the retention report, why Analytics has no thumbnail CTR, and the developer policies on scraping, 30-day storage and derived metrics. Use when someone uploads or edits videos by script, hits quotaExceeded or forbidden, pulls YouTube statistics or retention into code, or plans a YouTube tool.
---

# YouTube APIs

Facts checked 16 December 2026; sources in [reference.md](reference.md). Older tutorials are
wrong on quota and on upload privacy.

## Three ways to publish something by accident

1. **`privacyStatus` defaults to `public`**, and since 2 November 2026 uploads from
   unverified projects are no longer forced private. Old scripts that relied on that lock now
   publish. Set `private` explicitly.
2. **`notifySubscribers` defaults to `true`.** Set `False` for tests.
3. **`videos.update` clears what you leave out.** Sending a `snippet` with only a new title
   deletes the description and tags. Read, merge, write:

```python
video = yt.videos().list(part="snippet", id=video_id).execute()["items"][0]
snippet = video["snippet"]
snippet["title"] = new_title                     # the other fields go back as they were read
snippet.setdefault("defaultAudioLanguage", spoken_language)   # ask the user; if it is unset, an update sets en-US
yt.videos().update(part="snippet", body={"id": video_id, "snippet": snippet}).execute()
```

   The same trap in `status`: a script that only changes privacy and sends nothing else resets
   `embeddable` and `publicStatsViewable` to false and the licence to standard YouTube. Read
   `part="snippet,status"` and send the whole part back.

Show the user exactly what will change and get a clear yes before any insert, update or
delete. YouTube's policies require that consent too. Before writing, validate with
`youtube-metadata-check`.

## Quota (per project per day, resets at midnight Pacific)

| Call | Cost |
|---|---|
| `videos.insert` | own bucket: 100 calls |
| `search.list` | own bucket: 100 calls, each result page counts |
| `videos.list`, `channels.list`, `playlistItems.list`, `commentThreads.list` | 1 of 10,000 units |
| `videos.update`, `thumbnails.set`, playlist and comment writes | 50 |
| captions list / insert / update / download / delete | 50 / 400 / 450 / 200 / 50 |

- Do not use `search.list` to read a channel's uploads: take `contentDetails.relatedPlaylists.uploads`
  from `channels.list`, then page through `playlistItems.list`. 50 videos per unit.
- Ask `videos.list` for up to 50 IDs at once. Failed requests cost quota as well.
- A channel also has its own unpublished daily upload limit (`uploadLimitExceeded`), separate
  from quota.

## Uploads

Use resumable uploads: keep the session URI, send chunks in multiples of 256 KB, continue on
308, back off and retry on 5xx, start again on 404. A thumbnail over 2 MB also needs a
resumable upload (maximum 50 MB). Set `status.containsSyntheticMedia` and the paid promotion
field truthfully: since 16 November 2026 leaving the latter out declares nothing.

Title and thumbnail edits fail while an A/B test is running
(`UPDATE_TITLE_NOT_ALLOWED_DURING_TEST_AND_COMPARE`, or `forbidden` on thumbnails).

## OAuth

- Upload: `youtube.upload`. Update: `youtube` or `youtube.force-ssl`; `youtube.upload` is not
  enough. Analytics: `yt-analytics.readonly` with `youtube.readonly`; revenue needs
  `yt-analytics-monetary.readonly`.
- In "Testing" status refresh tokens expire after **7 days**: the usual reason a script dies
  every week.
- Ask for the smallest scope. Keep the client secret and tokens out of the repository and out
  of chat. The user signs in themselves.

## Analytics

- Retention: `metrics=audienceWatchRatio,relativeRetentionPerformance`,
  `dimensions=elapsedVideoTimeRatio`, `filters=video==ID`. One video per request, 100 points,
  each labelled by the **end** of its interval. `youtube-retention` reads the JSON, but see the
  derived-metrics rule below: for a creator's own review prefer the Studio CSV.
- Thumbnail impressions and CTR are in the bulk **Reporting API** (`channel_reach_basic_a1`)
  or a Studio export.
- Data is 48 to 72 hours late. Compare `engagedViews`, not `views`, across August and November
  2026.

## Policies that decide what you may build

- No scraping and no downloading of video or audio. Do not add yt-dlp style features.
- Public statistics of channels you are not authorised for must be deleted or refreshed within
  **30 days**.
- **Derived metrics are not allowed by default**: scores computed from API data, such as an
  "outlier score", need YouTube's approval. Statistics a creator exports from their own Studio
  do not come from the API, but whether the policy reaches them is not stated: ask YouTube
  before selling such a product.
- More quota needs a compliance audit.
