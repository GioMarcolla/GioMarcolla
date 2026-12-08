# Set up the GioMarcolla profile

Upload the contents of this folder, including the hidden `.github` directory, to the root of the public `GioMarcolla/GioMarcolla` repository. Enable Actions if needed, select **GitHub Actions** as the publishing source in **Settings → Pages**, then run **Refresh profile** from the Actions tab. It also runs nightly and after configuration changes on `main`.

Edit `profile.json` to add your information. A GitHub link appears by default. Add site and social links, featured apps, and a YouTube channel when you have the URLs you want to publish.

| Field | Value |
| --- | --- |
| `bio`, `location`, `current_focus` | Public text. The About card can also use your public GitHub bio and location. |
| `website` | HTTPS URL for your site. It also links the header. |
| `links` | List of objects with `label` and `url`, such as a YouTube channel, X, or LinkedIn. |
| `projects` | List of objects with `title`, `url`, `description`, and optional `repo` in `owner/name` form. Add optional `links` objects with `label` and `url` for store or demo links. With an empty list, the generator finds up to four active public repositories. |
| `youtube_channel_id` | The channel ID beginning with `UC`. The three latest public uploads come from the channel feed. |

The workflow uses GitHub's built-in token. If GitHub denies the GraphQL contribution query for that token, add a repository Actions secret called `PROFILE_TOKEN` with an account token that can read the profile data. GitHub documents the optional `read:user` scope for private contribution counts. Public repository stars and release-asset downloads are summed across public, non-fork repositories.

The SVGs and README are generated. Make edits in `profile.json` or the generator. To try a local render with sample data in a separate directory, run `python3 scripts/refresh.py --demo --output /tmp/gio-profile-preview`.

The profile keeps the last 30 days visible. The contribution history link opens the GitHub Pages archive with the ten most recent calendar years and full-year/Q1–Q4 views. The same workflow refreshes both.
