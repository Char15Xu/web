# Charles Xu's personal website

A static website: edit the HTML directly, with no dependency installation or build step.

Run `python3 -m http.server 8000` from this directory and open `http://localhost:8000`.

The homepage content lives in `index.html`. Shared design tokens, typography, viewport behavior, and controls live in
`assets/css/site.css`. Homepage components live in `assets/css/home.css`; course
and writing components live in `assets/css/style.css`:

- `site-shell`: a centered reading column with fluid side gutters.
- `site-header`, `site-nav`, `contact-links`: a compact responsive grid.
  Wide views use one row: name, navigation, contacts, and a single theme button.
  Narrow views use two rows: name with contacts, then navigation with the theme button.
  Header controls use 32px targets; the name is 32px on wide screens and 26–28px on small screens.
- `name-first`, `name-surname`: a left-aligned type/delete animation with a literal space before Xu; respects reduced motion and pauses in hidden tabs.
- `content-section`, `section-title`, `prose`: consistent section and text spacing.
- `section-disclosure`, `disclosure-summary`: native details/summary components with keyboard support. About Me, Education, and the Builds container start expanded; Agent, System, and Writings start collapsed. Main headings retain their hashtag styling; only subgroups use rotating triangles. Navigation reopens a collapsed main section.
- Builds has two collapsible groups, in order: Agent (Industrial Agent Interoperability via MCP, ASL Agent, TAI), then System (Quake Cache, Libem, SimPoser).
- `entry`: shared entry spacing without dividers, composed with `education-item` or `project-item`.
- `education-logo`: equal square SVG windows crop existing wordmarks to their school symbols.
  The badge and full text block use vertically centered grid columns.
- The fixed header is a full-width opaque surface, including safe-area padding and the section-marker gutter. Its measured height reserves space in the page.
- `project-heading`: keeps the GitHub action with its title, including on narrow screens.
- `project-meta-row`, `project-tag`, `writing-tag`: compact wrapping metadata.
- `writing-list`: a text-first collection of linked articles.

Use these classes for new content instead of adding per-entry CSS or separate mobile
markup. The design tokens at the top of the stylesheet control colors, width, and spacing.
All pages use system fonts and share the same theme controls; no pages depend on Bootstrap.
All text and links remain available without JavaScript.

`assets/js/site.js` enhances section navigation and animates the name. `assets/js/theme.js` shares
system light/dark appearance with coursework and article pages. Manual toggles apply to the current page until reload or a system appearance change. Those pages use the same design system with `assets/css/style.css` for their content components.

Layout hierarchy uses 4/8/16/24/32/48px spacing: 8px within related groups,
24px between entries, 32px between project groups, and 48px between major sections.
The reading column has a 680px maximum. One shared horizontal grid applies to
home, course, article, and generated pages: at least 24px outside the layout,
a 16px marker lane, then an 8px marker-to-text gap. The marker lane is reserved
inside the layout. Header text, section text, body content, and footer share the
reading edge after that lane. On wider screens only the outside margins grow;
the 8px internal gap stays unchanged. The fixed header uses the same grid and
is fully opaque.
Guidance: [Carbon spacing](https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview),
[GOV.UK responsive layout](https://design-system.service.gov.uk/styles/layout/), and
[W3C target sizes](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html).

The viewport clips horizontal overflow, permits vertical touch panning and pinch zoom,
and disables overscroll bounce through native CSS. It does not intercept wheel or
touch events or create a second scrolling container around the fixed header.

Accent color: `#5779B0`, sampled from the supplied Desktop selection screenshot
with its embedded Display P3 profile converted to sRGB.

About Me cycles Thinking / Working / Debugging / Eating / Reading / Walking /
Pondering / Learning / Creating / Listening / Watching / Connecting / Playing /
Resting as whole words with a gentle vertical fade, a breathing blue dot, and a soft text sheen. Animation runs only while visible, pauses in
hidden tabs, and becomes a static Thinking label for reduced motion.

Navigation follows explicit tab selections during anchor scrolling and switches
back to section tracking on wheel, touch scrolling, keyboard scrolling, or scrollbar
interaction. Reloading keeps the configured default disclosures collapsed.

## Obsidian publishing

Write in the dedicated local Obsidian `website` folder. Use `website preview`,
`website check`, or `website publish` from any Terminal directory. Run
`python3 scripts/publish.py preview` for an isolated draft preview and
`python3 scripts/publish.py check` to validate opted-in content. The explicit
`publish` command generates pages, updates the Writings list, and pushes a
confirmed content release through existing GitHub Pages hosting.
See [the publishing guide](docs/publishing.md) for setup, supported content,
privacy boundaries, and the two Finder launchers. No extra packages are required.
