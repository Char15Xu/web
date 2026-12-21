# Writing from Obsidian

Authoring folder: `~/wiki/website` in your local **wiki** vault.
Only this dedicated subfolder is a publishing source; the rest of the vault is excluded. No Obsidian plugins or
additional Python packages are required.

## Terminal commands (recommended)

Run these from any directory in Terminal:

```sh
website preview
website check
website publish
website help
```

`preview` opens a local draft preview; press **Control-C** to stop it. Rerun after
editing to refresh the snapshot. `check` validates without publishing. `publish`
shows the release and asks you to type `publish` before uploading.

The command is installed at `~/.local/bin/website`, which is already
on your PATH. If a Terminal session cannot find it, use that full path.
You do not need to change directories first.

## Finder launchers (optional)

The launchers are files to open in Finder, not Obsidian Command Palette commands.

1. Open Finder and press **Command-Shift-G** (Go to Folder).
2. Paste `~/wiki/website` and press Return.
3. Double-click **Preview Website.command** or **Publish Website.command**.

Obsidian normally hides `.command` files. To get to this folder from Obsidian,
right-click `START HERE` and choose **Reveal in Finder**. If the wiki vault is not
open, use Obsidian's vault switcher → Open folder as vault → `~/wiki`.

## Write and preview

1. Open the local **wiki** vault in Obsidian. Open `website`.
2. Duplicate `website/_templates/Article.md` into `website`, give it a descriptive
   filename, and edit its properties: title, slug, date, description, tags.
   Keep `publish: false` and `status: draft` while writing.
3. Write ordinary Markdown. The title property becomes the page's first heading;
   do not repeat it in the body. Use `##` for sections.
4. Put attachments in `website/_attachments`. Drag them into your note, or use
   `![[_attachments/photo.png]]`. Standard Markdown images work too.
5. Run `website preview` in Terminal. It opens an isolated copy at
   http://127.0.0.1:8001/#Writings including drafts. Click Writings to expand it.
   The preview reflects a snapshot: stop with Control-C and rerun after edits.
   Its server remains active while the Terminal window is open.

The preview directory is outside Git and is removed when its server stops.
Nothing is uploaded during preview. The ordinary site on port 8000 is unchanged.

## Publish

1. Preview the article, then set `publish: true` in Obsidian.
2. Run `website publish` in Terminal. It validates the release and lists
   every eligible note and any removals. Type `publish` to confirm.
3. The command generates pages, commits only `index.html` and generated
   `writings/` content, and pushes `main` to the site's existing GitHub Pages
   source. GitHub Pages rebuilds https://xucharles.com/; publishing is not instant.

Publishing requires GitHub push access and a committed/synchronized website
repository (local commits ahead of origin are listed and included). If other website edits are unfinished, the command stops rather than
mixing those changes into the release. Any committed local website updates are listed before confirmation and included in the push. If a push fails, the local content commit is
retained; resolve the Git issue and push that commit rather than deleting your notes.

Every note with `publish: true` in this folder is included on every release.
Changes to already-published notes are included too. Changing one to false or
moving/deleting it removes its generated page on the next confirmed release.
Keep a published note's slug stable to preserve incoming links.

## Supported content

- Flat Obsidian properties: single-line text, booleans, dates, and simple lists.
  Nested YAML, multiline YAML property values, and YAML aliases are unsupported.
- Ordinary Markdown headings, lists, tables, fenced code, and existing math support.
- Obsidian image embeds and links to other included website notes. Targets must
  be unambiguous; links to private/unpublished notes stop publication.
- Local media must be inside `website`; symlinks/path traversal outside it are
  rejected. The importer copies referenced media only, under hashed filenames.
- Use Markdown images instead of raw HTML embeds. Note transclusions, Obsidian
  block/heading wikireferences, plugin-only diagrams, and callout styling are not
  supported. Standard Markdown links to headings can use explicit anchors.
- Place images consecutively with no blank line between them for an equal-column
  comparison. Separate them with a blank line for standalone images. The shared
  article renderer preserves proportions, limits heights, and stacks comparisons
  when space is narrow. Existing HTML figure captions also retain shared styling.
- Video/PDF attachments are published as downloadable links; inline playback is
  not added automatically.

## Shared layout

All generated pages use `templates/writing/index.html`, `assets/css/site.css`,
`assets/css/style.css`, and `assets/js/article.js`, just like the existing articles.
Content has no per-article CSS. Updating those shared files changes existing and
future posts. Template changes propagate to generated pages on the next release;
legacy CS180 pages retain their URLs and can use the same shared CSS/renderer.

The homepage has one marked generated region above the existing writing links.
The importer only replaces that region and its own manifest-listed pages. The
vault itself is never a Git publication source; only opted-in converted notes and
their referenced attachments enter the website repository.

## Terminal equivalents

```sh
cd ~/web
python3 scripts/publish.py check
python3 scripts/publish.py preview
python3 scripts/publish.py publish
```

Source folder configuration is in the ignored `.publish-local.json`. The source must be named `website` and contain the installed `.website-publishing.json`
marker. The importer rejects the vault root, an unmarked folder, or a symlinked
source. Notes and attachments resolving outside this folder are rejected. The commands do not watch saves or auto-publish edits.
