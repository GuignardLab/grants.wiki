# Automating the weekly wiki refresh

The wiki has two generators:

- **`update_wiki.py`** — regenerates the dated call lists (Home, Open/All/Closed
  calls, by funder, sidebar) from
  [appelsprojetsrecherche.fr](https://www.appelsprojetsrecherche.fr/). This is
  the one worth running **weekly** (calls change often).
- **`build_grant_pages.py`** — regenerates the curated `Grant-Programmes.md`
  index and one `Grant-*.md` page per grant programme from the hand-maintained
  dataset inside that script. Run it **manually** whenever you edit a grant's
  info (amounts/timing change roughly yearly, so no schedule is needed).
  Each grant page ends with a **"💬 Comments & lab notes"** section that anyone
  can edit directly in the wiki: everything below the `LAB-COMMENTS:START`
  marker is **preserved** the next time the page is regenerated, so hand-written
  comments are never overwritten by the generator.

Neither generator touches the other's pages, but `update_wiki.py` does *import*
`build_grant_pages.py`'s dataset (read-only) so that live calls from a funder with
a curated page get a "programme info" link back to it — keep both files in the
same directory. There's also a third, fully hand-curated page,
**`Applications-Tracker.md`**, that tracks what the lab has applied to; neither
generator ever writes to it.

To automate the weekly `update_wiki.py` run, pick **one** of the two options below.

## Option A — GitHub Actions (recommended, runs in the cloud)

Runs on GitHub's servers, so your machine does not need to be on, and the whole
lab sees the refreshed wiki.

Because GitHub **wikis cannot host their own Actions**, the workflow lives in the
**code repo** and pushes to the wiki:

1. In the [`GuignardLab/grants`](https://github.com/GuignardLab/grants) repo,
   create the file `.github/workflows/update-wiki.yml` with the contents of
   [`update-wiki.yml`](update-wiki.yml) (next to this README).
2. Commit it to the default branch. That's it — no secrets to configure: the
   built-in `GITHUB_TOKEN` (with `contents: write`) can push to the same repo's
   wiki.
3. It then runs every **Monday 06:00 UTC**. You can also trigger it any time
   from the repo's **Actions → Update grants wiki → Run workflow** button.

If the token ever fails to push the wiki (rare, on some org settings), create a
Personal Access Token with `repo` scope, add it as a repository secret named
`WIKI_TOKEN`, and replace `secrets.GITHUB_TOKEN` with `secrets.WIKI_TOKEN` in
the workflow.

## Option B — Local schedule on a Mac (launchd)

Runs from your machine; simplest, but only works when the Mac is on and only you
push the updates. Save this as
`~/Library/LaunchAgents/wiki.grants.update.plist`, then
`launchctl load ~/Library/LaunchAgents/wiki.grants.update.plist`.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>wiki.grants.update</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/zsh</string>
    <string>-lc</string>
    <string>cd /Users/leo.guignard/dvlp/grants.wiki &amp;&amp; /usr/bin/python3 update_wiki.py &amp;&amp; git add -A &amp;&amp; git diff --cached --quiet || git commit -m "Weekly wiki refresh" &amp;&amp; git push</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Weekday</key><integer>1</integer>
    <key>Hour</key><integer>9</integer>
    <key>Minute</key><integer>0</integer>
  </dict>
  <key>StandardErrorPath</key><string>/tmp/wiki-update.log</string>
  <key>StandardOutPath</key><string>/tmp/wiki-update.log</string>
</dict>
</plist>
```

(For a Linux server the cron equivalent is:
`0 9 * * 1 cd /path/to/grants.wiki && python3 update_wiki.py && git commit -am "Weekly wiki refresh" && git push`.)
