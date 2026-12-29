import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cheekylinks  # noqa: E402

SITE = {
    "url": "https://example.com",
    "cheekylinks": {"exceptions": ["https://github.com/lanyonssg", "docs.example.org", "https://q.test/p?id=1"]},
}


def render(html, name="index.html", site=SITE):
    result = cheekylinks.after_render(site, {}, html, Path(name))
    return html if result is None else result


class Destinations(unittest.TestCase):
    def assert_new_tab(self, expected, hrefs, site=SITE):
        for href in hrefs:
            with self.subTest(href=href):
                out = render(f'<a href="{href}">x</a>', site=site)
                if expected:
                    self.assertEqual(out, f'<a target="_blank" rel="noopener" href="{href}">x</a>')
                else:
                    self.assertEqual(out, f'<a href="{href}">x</a>')

    def test_other_sites(self):
        self.assert_new_tab(True, [
            "https://other.com", "http://other.com/a?b=c&amp;d=e", "//other.com/x", "HTTPS://OTHER.COM",
            "https://example.com.other.com/", "https://other.com/share?u=https://example.com/post",
            "https://example.com:8443/", "https://other.com/?ref=<?= $id ?>",
        ])

    def test_own_site(self):
        self.assert_new_tab(False, [
            "https://example.com", "https://example.com/", "http://example.com/a#b", "//example.com/a",
            "https://EXAMPLE.com:443/a", "https://example.com?a=b",
        ])

    def test_relative_and_non_web(self):
        self.assert_new_tab(False, [
            "/some-page", "some-page.html", "../up", "#top", "?page=2", "", "mailto:a@other.com",
            "tel:+123", "javascript:void(0)",
        ])

    def test_exceptions(self):
        self.assert_new_tab(False, [
            "https://github.com/lanyonssg", "https://github.com/lanyonssg/lanyon", "http://docs.example.org/a",
            "https://q.test/p?id=1",
        ])
        self.assert_new_tab(True, [
            "https://github.com/", "https://github.com/lanyonssg-fake", "https://q.test/p?id=12",
        ])

    def test_site_in_subdirectory(self):
        site = {"url": "https://me.github.io/blog/"}
        self.assert_new_tab(False, ["https://me.github.io/blog", "https://me.github.io/blog/a"], site)
        self.assert_new_tab(True, ["https://me.github.io/other"], site)

    def test_unknown_or_malformed_host(self):
        self.assert_new_tab(False, ["<?= $url ?>", "https://<?= $host ?>/a", "https://[bad/", "https://a.com:port/"])


class Markup(unittest.TestCase):
    def test_replaces_target_and_keeps_rel(self):
        self.assertEqual(
            render("""<a class='b' target=_self\n rel="nofollow" href='https://other.com' download>x</a>"""),
            """<a target="_blank" rel="nofollow noopener" class='b' href='https://other.com' download>x</a>""",
        )

    def test_is_idempotent(self):
        once = render('<a href="https://other.com">x</a>')
        self.assertEqual(render(once), once)

    def test_tag_variants(self):
        new = ' target="_blank" rel="noopener"'
        for before, after in [
            ("<A HREF=https://other.com/>x</A>", f"<A{new} HREF=https://other.com/>x</A>"),
            ('<area href="https://other.com" />', f'<area{new} href="https://other.com" />'),
            ('<svg><a xlink:href="https://other.com"/></svg>', f'<svg><a{new} xlink:href="https://other.com"/></svg>'),
            ('<a title="a > b" href="https://other.com">', f'<a{new} title="a > b" href="https://other.com">'),
            ('<a class="<?= f("x") ?>" href="https://other.com">', f'<a{new} class="<?= f("x") ?>" href="https://other.com">'),
        ]:
            with self.subTest(before=before):
                self.assertEqual(render(before), after)

    def test_leaves_non_links_alone(self):
        for html in [
            '<!-- <a href="https://other.com"> -->',
            "<script>s = \"<a href='https://other.com'>\"</script>",
            '<?php echo "<a href=\\"https://other.com\\">"; ?>',
            '<?php echo "<a href=\\"https://other.com\\">";',
            '<textarea><a href="https://other.com"></textarea>',
            '<link href="https://other.com"><abbr href="https://other.com">',
            '<a name="x" data-href="https://other.com">',
            '&lt;a href="https://other.com"&gt;',
        ]:
            with self.subTest(html=html):
                self.assertEqual(render(html), html)

    def test_file_types(self):
        link = '<a href="https://other.com">x</a>'
        for name in ("a.html", "a.PHP", "a.md", "a.svg"):
            self.assertNotEqual(render(link, name), link, name)
        for name in ("a.js", "a.txt", "a.json", "robots"):
            self.assertEqual(render(link, name), link, name)


class Settings(unittest.TestCase):
    def warnings(self, site):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cheekylinks.before_build(site)
        return out.getvalue()

    def test_warnings(self):
        self.assertEqual(self.warnings(SITE), "")
        self.assertIn("no `url`", self.warnings({}))
        self.assertIn("mailto://x", self.warnings({"url": "example.com", "cheekylinks": {"exceptions": ["mailto://x"]}}))

    def test_missing_or_odd_settings(self):
        link = '<a href="https://other.com">x</a>'
        for settings in (None, {}, [], {"exceptions": None}, {"exceptions": []}):
            self.assertIn("_blank", render(link, site={"cheekylinks": settings}))
        self.assertEqual(render(link, site={"cheekylinks": {"exceptions": "other.com"}}), link)


if __name__ == "__main__":
    unittest.main()
