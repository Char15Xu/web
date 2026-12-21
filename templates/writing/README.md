# Writing Template

Use this template when you want to write a new page in Markdown and render it with the same visual style as the rest of the website.

## Add a New Writing

1. Copy this folder to the new URL path.

```bash
cp -R templates/writing writings/my-new-note
```

2. Write the article in Markdown.

Edit:

```text
writings/my-new-note/index.md
```

Example:

```md
# My New Note

Intro paragraph.

## Section

Some text, code like `this`, math like $x^2$, and images:

![Alt text](media/image.png)
```

3. Update the browser title.

Edit:

```text
writings/my-new-note/index.html
```

Change:

```html
<title>Writing Title</title>
```

to:

```html
<title>My New Note</title>
```

4. Add the page to the homepage writing list.

Edit the writings section in:

```text
index.html
```

Example:

```html
<li><a href="/writings/my-new-note/">My New Note</a> <span class="writing-detail"><span class="writing-tag topic-notes">Learning Notes</span> Short description.</span></li>
```

5. Preview locally.

From the project root:

```bash
python3 -m http.server 8001
```

Open:

```text
http://localhost:8001/writings/my-new-note/
```

## How It Works

The page style comes from `/assets/css/style.css`, and Markdown rendering comes from `/assets/js/article.js`. In normal use, write the content in `index.md`; the matching `index.html` loads and renders it automatically.
