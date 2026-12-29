# cheekylinks

A [Lanyon](https://github.com/lanyonssg/lanyon) plugin that makes links to
other sites open in a new tab. Links within your own site open as usual.

It works on the finished page, so it covers every link: from Markdown,
layouts, includes, or plain HTML.

## Setup

In your site's `_config.yml`:

```yaml
url: https://example.com

plugins:
  - https://github.com/lanyonssg/cheekylinks.git

cheekylinks:
  exceptions:
    - https://github.com/lanyonssg
    - docs.example.org
```

If another plugin adds links in its `after_render` hook, list cheekylinks after
it so those links are covered too.

You can also copy `cheekylinks.py` into your site's `_plugins/` directory
instead of listing it under `plugins`.

## Which links stay in the same tab

- Relative links, such as `/some-page`, `page.html` or `#section`.
- Links to `url`, your site's address.
- Links to anything in `exceptions` (optional).
- Links that aren't web pages, such as `mailto:` and `tel:`.

Every other link gets `target="_blank"`, replacing any `target` it already
had, and `rel="noopener"`, added to any `rel` it already had.

`url` and each exception cover that address and every page below it, over
both `http` and `https`. `https://github.com/lanyonssg` covers
`https://github.com/lanyonssg/lanyon` but not the rest of GitHub. Subdomains
are separate: list `www.example.com` if you link to it as well as
`example.com`.

An address that only appears inside another link doesn't count, so
`https://social.example/share?url=https://example.com` opens in a new tab.

## Which files it changes

`.html`, `.htm`, `.xhtml`, `.php`, `.md`, `.markdown` and `.svg`. Links that
PHP or JavaScript creates when the page is viewed are not changed.

Lanyon doesn't convert Markdown to HTML itself yet. A `[text](url)` link is
covered once something has turned it into HTML before the page is finished.

## Tests

```
python3 -m unittest discover tests
```
