# Kindle calendar + weather dashboard (free cloud version)

A free GitHub job draws a 600x800 black-and-white picture every 30 minutes
(date, Shanghai and Hua Hin weather side by side with a 3-day forecast, and your next 7 days of events from Outlook and Apple calendars merged into one list).
Your Kindle downloads that picture and shows it. No NAS or server needed.

```
GitHub (free)  --draws picture every 30 min-->  web address  <--downloads--  Kindle
```

## Privacy: read this first

The picture is published on a public web address. Anyone who knows the address
could see it, including your event titles. To keep it private-ish:

1. Use a long random picture name (step 4 below). Nobody can find it by guessing.
2. Or set `"show_event_titles": false` in `config.json`, and events show as "Busy".
3. Never put the calendar link (ICS URL) in any file. It goes in a GitHub *secret*.

## Part 1: put it on GitHub (about 15 minutes)

1. Make a free account at github.com. Create a **new public repository**
   (for example `kindle-dashboard`).
2. Upload everything in this folder to the repository, including the hidden
   `.github` folder. (On the repository page: Add file > Upload files. If the
   `.github` folder won't upload by drag-and-drop, use "Create new file" and type
   `.github/workflows/render.yml`, then paste the contents.)
3. `config.json` is already set up for **Shanghai** and **Hua Hin** (coordinates are
   approximate city-centre values). To change a place, edit its name, `latitude`,
   `longitude` and `timezone` (pencil icon on GitHub). `units` can be `metric` or
   `imperial`. Only the first two places are drawn.
4. Add two secrets: Settings > Secrets and variables > Actions > New repository secret
   - `IMAGE_NAME`: a long random word, like `x7k2m9q4vz81pa`
   - `OUTLOOK_ICS_URL`: your Outlook calendar's ICS link (see below)
   - `APPLE_ICS_URL`: your Apple/iCloud calendar's link (see below)
   Both calendars are merged into one list, and an event that appears on both is
   shown once. You can add just one, or neither for now (the screen then shows
   "Nothing scheduled").
5. Turn on publishing: Settings > Pages > Source = **GitHub Actions**.
6. Run it: Actions tab > "render-dashboard" > Run workflow. Wait about a minute.
7. Your picture is at
   `https://YOUR-USERNAME.github.io/YOUR-REPO/YOUR-IMAGE-NAME.png`
   Open that address in a browser. You should see the dashboard.

### Getting your calendar link
- **Google Calendar:** Settings > your calendar > Integrate calendar >
  "Secret address in iCal format". Copy that link.
- **Apple/iCloud:** Calendar app > right-click the calendar > Share Calendar >
  Public Calendar > copy the link (change `webcal://` to `https://`).
- **Outlook:** Outlook.com > Settings > Calendar > Shared calendars > Publish a
  calendar > choose the calendar, permission "Can view all details" > Publish >
  copy the **ICS** link. Work or school Microsoft 365 accounts often have this switched
  off by the administrator. If you don't see the option, tell me, and we'll find another way.

Treat this link like a password.

## Part 2: first test on the Kindle

Only do this when step 7 shows the picture in your browser.

1. Open `kindle/dashboard-test.sh` and replace the `URL=` line with your address.
2. Plug in the Kindle and copy the file into its `documents` folder.
3. Eject, turn Wi-Fi on, and tap the new item in the library (or run it the way the
   KindleModding Scriptlets page describes).
4. If the picture appears: the hard part is done.
5. If not, look at `dashboard-test.log` at the top level of the Kindle drive and
   send it to me. It records exactly what failed.

This test deliberately does not take over the screen. The always-on version
(refreshing every 30 minutes) comes after we know the download works.

## Known risks (honest list)

- An old Kindle may not trust GitHub's web security certificate. The test script
  retries without certificate checks (fine for a public picture) and the log will show it.
- The Kindle's way of running scripts changed with the newer jailbreaks. If tapping
  the item does nothing, we adapt it to the Scriptlets format.
- GitHub scheduled jobs can run a few minutes late. Fine for a dashboard.
