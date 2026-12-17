# stephanielavontrotter.com

Stephanie Lavon Trotter's website. Every change saved here is published by itself within a few minutes.

## Adding a show

1. [Open the list of shows](../../edit/main/shows.txt) and sign in to GitHub if it asks.
2. Copy one of the shows, paste it on a line of its own, and change the details. It can go anywhere in the list.

   ```
   2027-01-23 | 7:30pm • [Extradition Plays Byrd](https://extraditionpdx.com/epb) • Leaven Community • Portland, OR
   ```

3. Press the green **Commit changes…** button, then **Commit changes** again.

The website updates a few minutes later. It writes out the date, puts the shows in order, and moves each one to "past" the day after it happens. To fix or remove a show, change or delete its line the same way.

The notes at the top of the list explain dates, links and italics.

**If a show doesn't appear,** look at the [list of updates](../../actions). A red ✗ usually means a line in the list needs fixing. Click it to see which line and why. The website stays as it was until the line is fixed. If there's no ✗, check the year, because a date that's over goes to "past", and check that the line doesn't start with #.

## Changing anything else

| To change | Look in |
|---|---|
| Shows | `shows.txt` |
| Words, links, videos and music | `pages/` (one file for each page) |
| The menu and footer | `pages/_layout.html` |
| Photos | `photos/` (put a JPEG here, then use its name in a page) |
| Colors, type and spacing | `static/style.css` |
| The slideshow, the photo viewer and moving shows to "past" | `static/site.js` |
| How it's all put together | `src/stephanietrotter_com/` |

To see changes before publishing, install [uv](https://docs.astral.sh/uv/) and run this, then open http://localhost:8000:

```
uv run stephanietrotter-com preview
```

Reload the page after each change. `uv run pytest` checks the code.

The blog is separate: it lives at https://soundofconscience.blogspot.com and the site only links to it.

## Publishing from a new repository

Free GitHub accounts can only publish from a public repository. The first update fails, because publishing has to be switched on once:

1. In **Settings → Pages**, set **Source** to **GitHub Actions**.
2. In the **Actions** tab, open **Publish the site** and press **Run workflow**.

The address appears in **Settings → Pages**.

## Going live at www.stephanielavontrotter.com

The old site stays up until step 4, so there's no rush. After step 1 only Stephanie's account can change the settings, so she needs to be signed in for steps 3 and 5.

1. Move this repository to Stephanie's GitHub account: **Settings → General → Transfer ownership**. She gets an email and has one day to accept. Then follow the two steps above, signed in as her.
2. Get what's needed from the old site while it's still there:
   - Compare `shows.txt` with its "upcoming" page. The list was copied on December 16, 2026, so add anything newer.
   - Export the addresses people left under "stay in the loop" from Square.
3. In **Settings → Pages**, enter `www.stephanielavontrotter.com` as the **Custom domain** and save. Do this before changing anything at the domain company, so nobody else can claim the address.
4. At Register.com, where the domain is managed, replace the **A** records for `www` and `@` with these. Leave the **MX** and **TXT** records alone, because they run the domain's email.

   | Name | Type | Value |
   |---|---|---|
   | `www` | CNAME | `ACCOUNT.github.io` (Stephanie's account name) |
   | `@` | A | `185.199.108.153` |
   | `@` | A | `185.199.109.153` |
   | `@` | A | `185.199.110.153` |
   | `@` | A | `185.199.111.153` |

5. When **Settings → Pages** offers it, tick **Enforce HTTPS**. This can take up to a day.
6. Run the workflow once more, so the "page not found" page uses the new address.
7. Check the site, the email and the videos. Wait a few days before closing the Square account.
