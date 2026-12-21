(() => {
  const content = document.getElementById("content");
  if (!content || !window.marked) return;

  const markdownSource = content.dataset.markdownSrc || "./index.md";

  const arrangeMedia = () => {
    content.querySelectorAll('img, video').forEach((media) => {
      // Let the shared layout size media instead of old per-image dimensions.
      ['width', 'height', 'max-width', 'max-height'].forEach(property => media.style.removeProperty(property));
      media.removeAttribute('width');
      media.removeAttribute('height');
    });
    content.querySelectorAll('p, div').forEach((group) => {
      const items = Array.from(group.children);
      const isMedia = item => item.matches('img, video, figure') ||
        (item.matches('a') && item.querySelector('img, video'));
      if (items.length < 2 || !items.every(isMedia) ||
          Array.from(group.childNodes).some(node => node.nodeType === Node.TEXT_NODE && node.textContent.trim())) return;
      group.classList.add('article-media-grid');
      ['display', 'gap', 'align-items', 'justify-content'].forEach(property => group.style.removeProperty(property));
    });
  };

  const renderMath = (html) => {
    if (!window.katex) return html;

    const wrapper = document.createElement("div");
    wrapper.innerHTML = html;

    wrapper.innerHTML = wrapper.innerHTML.replace(/\$\$([\s\S]+?)\$\$/g, (match, math) => {
      try {
        return `<div class="math-display">${window.katex.renderToString(math.trim(), {
          displayMode: true,
          throwOnError: false,
        })}</div>`;
      } catch {
        return match;
      }
    });

    const walker = document.createTreeWalker(wrapper, NodeFilter.SHOW_TEXT);
    const textNodes = [];
    let node = walker.nextNode();
    while (node) {
      textNodes.push(node);
      node = walker.nextNode();
    }

    textNodes.forEach((textNode) => {
      const parent = textNode.parentElement;
      if (!parent || parent.closest("code, pre, script, style")) return;

      const text = textNode.textContent;
      if (!text || !text.includes("$")) return;

      const rendered = text.replace(/\$([^$\n]+?)\$/g, (match, math) => {
        try {
          return `<span class="math-inline">${window.katex.renderToString(math.trim(), {
            displayMode: false,
            throwOnError: false,
          })}</span>`;
        } catch {
          return match;
        }
      });

      if (rendered === text) return;
      const span = document.createElement("span");
      span.innerHTML = rendered;
      textNode.parentNode.replaceChild(span, textNode);
    });

    return wrapper.innerHTML;
  };

  fetch(markdownSource)
    .then((response) => {
      if (!response.ok) {
        throw new Error(`Could not load ${markdownSource}`);
      }
      return response.text();
    })
    .then((markdown) => {
      content.innerHTML = renderMath(window.marked.parse(markdown));
      arrangeMedia();
    })
    .catch((error) => {
      content.innerHTML = "<p>Error loading content.</p>";
      console.error(error);
    });
})();
