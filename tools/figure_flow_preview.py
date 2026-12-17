#!/usr/bin/env python3
"""Build a local, real-theme comparison of four NPF figure layouts.

Run from any directory:
  python3 tools/figure_flow_preview.py --output-dir preview/figure-flow
The production theme is read, never modified. Images retain their original ratio,
order, and native two-image row; source paragraphs remain ordinary body text.
"""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import preview

MODES = {
    "current": ("current.html", "現行", "本文・図版・続きの本文を、それぞれ独立した段に置く現在の表示です。"),
    "compact": ("index.html", "独立・余白を縮める", "図版は独立配置。枠の高さを画像に合わせ、前後の余白を縮めています。"),
    "inband": ("inband.html", "本文内・行取り", "本文と同じ段に図版を置きます。図版の下には本文を入れず、その幅の行を確保します。"),
    "wrap": ("wrap.html", "本文内・回り込み", "本文と同じ段の上側に図版を置き、その下にも本文が続きます。"),
}
DESCRIPTION = preview.Raw('<a href="https://github.com/metasta/nagame">縦書き tumblr テーマ『長雨』</a>。テキスト投稿・画像投稿（フォトセット・パノラマ含む）・動画投稿・引用・チャット投稿など、様々なタイプの投稿に対応します。このページはデモページ兼開発環境でもあるため時折表示が破綻します。失礼お許し下さい。')
TAGS = ["草枕", "歌川広重", "花鳥画", "長雨", "NPF混合投稿", "画像", "フォトセット", "続きを読む"]

# This executes inside the theme's existing prepare() function, before its media
# branch. It keeps the gallery in the same text run rather than rebuilding NPF.
PREPARE_INSET = """
      if (element && node.matches('.npf-gallery') &&
          container.closest('.post-content') && prototypeInsetFits(container, node)) {
        const inset = document.createElement('div');
        inset.className = 'figure-inset';
        container.insertBefore(inset, node);
        inset.append(node);
        prototypeSizeInset(inset, container);
        run.push(inset);
        return;
      }
"""

HELPERS = """
  const prototypeMode = document.body.dataset.figureMode;
  const prototypeInner = prototypeMode === 'inband' || prototypeMode === 'wrap';
  function prototypeDimensions(container, gallery) {
    const available = container.clientWidth;
    const lineLength = Math.max(384, Math.min(416, innerHeight * (innerWidth <= 608 ? .65 : .70)));
    const width = Math.min(400, available * .44);
    const rows = [...gallery.querySelectorAll(':scope > .npf_row')];
    const height = 50 + Math.max(0, rows.length - 1) * 8 + rows.reduce((sum, row) => {
      const images = [...row.querySelectorAll('img')];
      const total = images.reduce((value, image) => value + imageRatio(image), 0);
      return sum + (width - 50 - Math.max(0, images.length - 1) * 8) / total;
    }, 0);
    return { available, width, height, lineLength };
  }
  function prototypeInsetFits(container, gallery) {
    if (!prototypeInner) return false;
    const size = prototypeDimensions(container, gallery);
    // Leave at least ten 16px characters below a wrapped figure, and enough
    // neighbouring columns. This is a prototype fit policy, not a JLREQ rule.
    return size.available >= 640 && size.width >= 280 &&
      (prototypeMode !== 'wrap' || size.lineLength - size.height - 16 >= 160);
  }
  function prototypeSizeInset(inset, container) {
    const size = prototypeDimensions(container, inset.querySelector('.npf-gallery'));
    inset.style.setProperty('--figure-width', size.width + 'px');
    inset.style.setProperty('--figure-height', size.height + 'px');
  }
"""


def build(output: Path, fixtures: Path) -> None:
    template = (ROOT / "nagame-theme.html").read_text()
    settings = preview.MetaSettings()
    settings.feed(template)
    context = dict(settings.defaults)
    reading_font = next(value for title, value in settings.fonts if title == "Seiji")
    context.update({
        "select:Font": preview.Raw(reading_font), "select:LineLength": "26rem",
        "if:InkBleed": "0", "if:Ink bleed": "0",
        "Title": "長雨", "Name": "nagame-theme", "Description": DESCRIPTION,
        "MetaDescription": "長雨：草枕と花鳥画による図版配置の比較試作。",
        "Favicon": "assets/avatar.svg", "PortraitURL-96": "assets/avatar.svg",
        "AvatarShape": "square", "RSS": "https://nagame-theme.tumblr.com/rss",
        "BlogURL": "./index.html", "BlogLanguage": "ja", "CopyrightYears": "2014–2026",
        "CustomCSS": preview.Raw(""), "SearchQuery": "",
        "_blocks": {"showtitle": True, "showdescription": True, "description": True,
                    "showavatar": True, "indexpage": False, "permalinkpage": True,
                    "postsummary": True, "permalinkpagination": True},
        "_pages": [], "PreviousPost": "https://nagame-theme.tumblr.com/post/835051671995531264",
        "NextPost": "https://nagame-theme.tumblr.com/post/835051732886290432",
    })
    post = preview.fixtures()[0]
    title = "夏目漱石『草枕』／歌川広重の花鳥画"
    post.update({"_type": "text", "Title": "", "PostTitle": title, "PostSummary": title,
                 "Body": preview.Raw((fixtures / "post.html").read_text()),
                 "PostID": "835051721798598656", "PostType": "text", "TagsAsClasses": "",
                 "Permalink": "https://nagame-theme.tumblr.com/post/835051721798598656",
                 "RelativePermalink": "https://nagame-theme.tumblr.com/post/835051721798598656",
                 "DayOfMonth": "4", "DayOfMonthWithZero": "04",
                 "ReplyCount": "0", "ReblogCount": "0", "LikeCount": "0", "NoteCount": "0",
                 "_blocks": {"date": True, "notreblog": True}})
    context["PostSummary"] = title
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fixtures / "assets", output / "assets", dirs_exist_ok=True)
    shutil.copy2(fixtures / "README.txt", output / "README.txt")
    shutil.copy2(ROOT / "LICENSE.txt", output / "LICENSE.txt")
    css = (fixtures / "prototype.css").read_text()
    # Keep historical comparison baselines able to use their bundled font assets.
    template = template.replace('https://metasta.github.io/back-in-type-continued/assets/fonts/AsebiMincho2-Light.woff2', 'assets/AsebiMincho2-Light.woff2')
    for mode, (filename, label, explanation) in MODES.items():
        role = mode in {"inband", "wrap"}
        tags = TAGS + (["本文内図版"] if role else [])
        post["_tags"] = [{"Tag": tag, "TagURL": "https://nagame-theme.tumblr.com/tagged/" + preview.quote(tag)} for tag in tags]
        context["_posts"] = [post]
        modified = template.replace("  function prepare(container) {", HELPERS + "\n  function prepare(container) {")
        needle = "      const trail = element && node.matches('.reblog-trail');"
        modified = modified.replace(needle, PREPARE_INSET + needle)
        # The comparison is static, so a width breakpoint rebuilds the original
        # flow from its source. No duplicate DOM and no permanent resize loop.
        modified = modified.replace("      sizeCenteredFlows();", "      document.querySelectorAll('.figure-inset').forEach(inset => prototypeSizeInset(inset, inset.closest('.post-content')));\n      sizeCenteredFlows();")
        document = preview.render(preview.parse(modified), context)
        document = document.replace("<body", f'<body data-figure-mode="{mode}"', 1)
        document = document.replace("</head>", '<style id="tumblr-npf-defaults">' + preview.NPF_DEFAULT_CSS + '</style><style id="figure-prototype">' + css + '</style></head>')
        links = ''.join(f'<a href="{file}"' + (' aria-current="page"' if key == mode else '') + f'>{escape(name)}</a>' for key, (file, name, _) in MODES.items())
        author = "投稿タグに「本文内図版」を追加" if role else "配置用のタグは追加しない"
        panel = f'''<aside class="figure-comparison shell" aria-label="図版配置の比較">
<h2>図版配置の試作</h2><nav aria-label="図版配置を選ぶ">{links}</nav>
<p>{explanation}<br><span class="role-label">投稿者の指定：{author}</span><span id="figure-fit-status"></span></p>
</aside>'''
        document = document.replace('<nav class="site-nav shell"', panel + '\n<nav class="site-nav shell"')
        # Keep the demo shell, but make search/archive/title links lead back to
        # the real blog rather than a broken path under a local file URL.
        document = document.replace('href="/"', 'href="https://nagame-theme.tumblr.com/"')
        document = document.replace('action="/search"', 'action="https://nagame-theme.tumblr.com/search"')
        document = re.sub(r'href="(/(?:archive|day)/?[^\"]*)"', r'href="https://nagame-theme.tumblr.com\1"', document)
        document = document.replace('href="/archive"', 'href="https://nagame-theme.tumblr.com/archive"')
        footer = '''<div class="figure-comparison-footer shell"><p>公開デモの個別投稿をもとにしたローカル試作です。題名・本文・出典・画像の順序は各案で共通です。図版は『草枕』の挿絵ではなく参考図版です。</p><p>「本文内図版」は投稿全体への指定案です。画面が狭い場合、または回り込み後の行が短すぎる場合は、余白を縮めた独立配置になります。ライク・リブログの操作は見本です。</p></div>'''
        script = '''<script>
(() => {
  const inner = document.body.dataset.figureMode === 'inband' || document.body.dataset.figureMode === 'wrap';
  const status = document.getElementById('figure-fit-status');
  const content = document.querySelector('.post-content');
  const initialWidth = content.clientWidth;
  const initialLineLength = content.querySelector('.typeset').getBoundingClientRect().height;
  status.textContent = inner ? (content.querySelector('.figure-inset') ? '／本文内配置を表示中' : '／現在の幅では独立配置') : '';
  function measure() {
    const gallery = content.querySelector('.npf-gallery');
    const frame = gallery.getBoundingClientRect();
    const rectangles = [];
    content.querySelectorAll('p').forEach(paragraph => {
      const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        const range = document.createRange();
        range.selectNodeContents(node);
        rectangles.push(...range.getClientRects());
      }
    });
    const overlaps = rectangles.filter(rect => Math.min(rect.right, frame.right) - Math.max(rect.left, frame.left) > .5 && Math.min(rect.bottom, frame.bottom) - Math.max(rect.top, frame.top) > .5).length;
    const under = rectangles.filter(rect => rect.top >= frame.bottom && rect.left >= frame.left && rect.right <= frame.right).length;
    const images = [...gallery.querySelectorAll('img')].map(image => ({
      width: image.getBoundingClientRect().width, height: image.getBoundingClientRect().height,
      naturalWidth: image.naturalWidth, naturalHeight: image.naturalHeight
    }));
    const fonts = [];
    if (document.fonts) document.fonts.forEach(font => fonts.push({family:font.family,status:font.status}));
    document.documentElement.dataset.prototypeMetrics = JSON.stringify({
      mode: document.body.dataset.figureMode, width: innerWidth, inner: !!content.querySelector('.figure-inset'),
      overlapCount: overlaps, textBelowFigure: under, overflowX: document.documentElement.scrollWidth - innerWidth,
      images, fonts, paragraphs: [...content.querySelectorAll('p')].map(p => p.textContent)
    });
  }
  function scheduleMeasure() { requestAnimationFrame(() => requestAnimationFrame(measure)); }
  window.addEventListener('load', scheduleMeasure);
  document.addEventListener('load', scheduleMeasure, true);
  if (document.fonts) { document.fonts.ready.then(scheduleMeasure); document.fonts.addEventListener('loadingdone', scheduleMeasure); }
  scheduleMeasure();
  let timer;
  window.addEventListener('resize', () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const lineLength = content.querySelector('.typeset').getBoundingClientRect().height;
      if (inner && (Math.abs(content.clientWidth - initialWidth) > 1 || Math.abs(lineLength - initialLineLength) > 1)) location.reload();
    }, 180);
  }, {passive: true});
})();
</script>'''
        document = document.replace("</body>", footer + script + "</body>")
        document = re.sub(r'<a class="post_media_photo_anchor" data-big-photo="([^"]+)"', r'<a class="post_media_photo_anchor" href="\1" target="_blank" data-big-photo="\1"', document)
        (output / filename).write_text(document)
        print(output / filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "preview/figure-flow")
    parser.add_argument("--fixtures", type=Path, default=ROOT / "tools/fixtures/figure-flow")
    args = parser.parse_args()
    build(args.output_dir, args.fixtures)
