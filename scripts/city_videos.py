"""Rebuild only #event-video in the existing static city pages: python scripts/city_videos.py."""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "netlify-deploy"
DATA = json.loads((ROOT / "data/city-event-videos.json").read_text(encoding="utf-8"))
CITIES = json.loads((ROOT / "data/city-template-data.json").read_text(encoding="utf-8"))
ROUTES = {
    "wedding": ("חתונות", "דיגיי-תקליטן-לחתונה-", "חתונה"),
    "hena": ("חינות", "דיגיי-תקליטן-לחינה-אירוסין-", "חינות-אירוסין"),
    "bar": ("בר-מצווה", "דיגיי-תקליטן-לבר-מצווה-", "בר-מצווה"),
}
SECTION = re.compile(r'<section\b[^>]*\bid="event-video"[^>]*>.*?</section>', re.S)


def page_path(city, family):
    if family == "cities":
        return SITE / "ערים" / city["slug"] / "index.html"
    directory, prefix, service = ROUTES[family]
    if city["name"] == "אשדוד":
        return SITE / "שירותים" / service / "index.html"
    suffix = city["slug"].removeprefix("דיגיי-תקליטן-חרדי-דתי-לאומי-")
    return SITE / directory / (prefix + suffix) / "index.html"


def catalogue(home):
    # The opening player's markup can change without changing a filming location.
    featured = re.search(r'<div class="wide-video-box">.*?</div>', home, re.S)[0]
    opener = re.search(r'/embed/([\w-]+)\?', featured)[1]
    strip = home.split('<div class="home-video-strip"', 1)[1].split("</section>", 1)[0]
    order = re.findall(r'class="home-video-card" href="[^"]+watch=([\w-]+)#', strip)
    videos = {}
    for city, entries in [*DATA["cities"].items(), ("", DATA["other"])]:
        for item in entries:
            key = item["id"]
            if key in videos or not re.fullmatch(r"[\w-]{11}", key, re.ASCII):
                raise ValueError(f"Invalid or duplicate video ID: {key}")
            videos[key] = dict(item, city=city)
    if {opener, *order} != videos.keys() or len(order) + 1 != len(videos):
        raise ValueError("Check video IDs against data/city-event-videos.json before rebuilding")
    controls = strip[strip.index('<div class="home-video-strip-controls"'):].rstrip()
    videos[opener]["featured"] = featured
    return videos, opener, order, controls


def select(videos, opener, city, family):
    local = [key for key, v in videos.items() if v["city"] == city and
             (family == "cities" or v["event"] == family or
              (family == "hena" and v["event"] == "engagement"))]
    if family == "cities":
        return local[:2] or [opener]
    defaults = DATA["defaults"][family]
    if any(videos[key]["event"] != family for key in defaults):
        raise ValueError(f"Wrong event type for {family}")
    # Preserve the existing opening clips if they were already local.
    preferred = [key for key in defaults if key in local]
    return list(dict.fromkeys(preferred + local + defaults))[:len(defaults)]


def location(v):
    return ", ".join(filter(None, (v.get("venue"), v["city"])))


def label(v, city):
    prefix = "" if v["city"] == city else "דוגמה · "
    return escape(prefix + " · ".join(filter(None, (v["title"], location(v)))))


def frame(v, city, family):
    key, title = v["id"], label(v, city)
    reel = ' data-video-format="reel"' if family == "bar" and v.get("reel") else ""
    caption = ("דוגמה · " if v["city"] != city else "") + (v["city"] or v.get("venue", "מהאירוע"))
    if family == "cities" and v.get("featured") and v["city"] != city:
        box = re.sub(r'(data-youtube-title|aria-label|alt)="[^"]*"',
                     lambda m: f'{m[1]}="{"הפעלת הסרטון: " if m[1] == "aria-label" else ""}{title}"',
                     v["featured"])
        box = box.replace("לחצו להפעלה</span>", escape(caption) + "</span>")
        return f'<div class="ashdod-video-frame" style="grid-column:1/-1">{box}</div>'
    return f'''<div class="ashdod-video-frame"{reel}>
          <button class="youtube-facade" type="button" data-youtube-src="https://www.youtube-nocookie.com/embed/{key}?rel=0&amp;playsinline=1" data-youtube-title="{title}" aria-label="הפעלת הסרטון: {title}">
            <img src="https://i.ytimg.com/vi/{key}/hqdefault.jpg" width="480" height="360" alt="{title}" loading="lazy" decoding="async"><span class="youtube-facade-play" aria-hidden="true"></span><span class="youtube-facade-caption" aria-hidden="true">{escape(caption)}</span>
          </button>
        </div>'''


def card(v, city):
    key, title = v["id"], label(v, city)
    return f'<a class="home-video-card" href="../../video/index.html?watch={key}#adama" aria-label="פתיחת הסרטון בגלריה: {title}"><img src="https://i.ytimg.com/vi/{key}/hqdefault.jpg" width="480" height="360" alt="{title}" loading="lazy" decoding="async"><span>{title}</span></a>'


def video_section(catalog, city, family):
    videos, opener, order, controls = catalog
    chosen = select(videos, opener, city, family)
    clips = [videos[key] for key in chosen]
    local = [v for v in clips if v["city"] == city]
    examples = [v for v in clips if v["city"] != city]
    title = "דוגמאות מאירועים של DJ ATLANTIS" if len(clips) > 1 else "דוגמה מאירוע של DJ ATLANTIS"
    if local:
        events = {"wedding": "חתונה", "hena": "חינה", "bar": "בר מצווה", "engagement": "אירוסין"}
        title = "רגעים מאירועים" if family == "cities" else events[local[0]["event"]]
        title += " ב" + city
    notes = []
    for group, prefix in ((local, "צולם"), (examples, "דוגמה נוספת" if local else "צולם")):
        places = list(dict.fromkeys(filter(None, map(location, group))))
        if not places:
            continue
        if prefix == "צולם" and len(places) > 1:
            prefix = "הסרטונים צולמו"
        notes.append(prefix + " ב" + " וב".join(places) + ".")
    mixed = ' data-video-format="mixed"' if family == "bar" else ""
    frames = "".join(frame(v, city, family) for v in clips)
    cards = "\n          ".join(card(videos[key], city) for key in order if key not in chosen)
    return f'''<section class="section ashdod-section" id="event-video" aria-labelledby="event-video-title">
      <div class="ashdod-section-head">
        <p class="kicker">תיעוד מהאירועים שלי</p>
        <h2 id="event-video-title">{escape(title)}</h2>
        <p>{escape(" ".join(notes))}</p>
      </div>
      <div class="ashdod-video-list"{mixed}>{frames}</div>
      <div class="home-video-strip" aria-label="דוגמאות נוספות מאירועים">
        <div class="home-video-strip-stage">
          {cards}
        </div>
      </div>
      {controls}
    </section>'''


def rebuild(families=(*ROUTES, "cities")):
    catalog = catalogue((SITE / "index.html").read_text(encoding="utf-8"))
    updates = {}
    for family in families:
        for city in CITIES:
            path = page_path(city, family)
            page = path.read_bytes().decode("utf-8")
            if page.count('id="event-video"') != 1 or not SECTION.search(page):
                raise ValueError(f"Expected one event video section in {path}")
            section = video_section(catalog, city["name"], family)
            if "\r\n" in page:
                section = section.replace("\n", "\r\n")
            result = SECTION.sub(lambda _: section, page)
            if result != page:
                updates[path] = result
    for path, result in updates.items():
        path.write_bytes(result.encode("utf-8"))
    print(f"City video sections: {len(families) * len(CITIES)} checked, {len(updates)} updated")


if __name__ == "__main__":
    rebuild()
