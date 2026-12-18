from __future__ import annotations

import json
import re
import sys
import unittest
from html import unescape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CITY_ROOT = ROOT / "netlify-deploy" / "ערים"
CITY_DATA = json.loads((ROOT / "data" / "city-template-data.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(ROOT / "scripts"))
import city_videos as builder

VIDEO_DATA = builder.DATA["cities"]
SITE = CITY_ROOT.parent

OPENING_VIDEO = {"id": "56w3EG6TlTE", "title": "משה ורננה | חתונה חרדית מודרנית בהפרדה באולמי הרמוזו במודיעין | DJ ATLANTIS"}


def event_section(page: str) -> str:
    match = re.search(r'<section[^>]+id="event-video"[\s\S]*?</section>', page, re.I)
    if not match:
        raise AssertionError("event-video section is missing")
    return match.group(0)


class CityVideoSectionsTest(unittest.TestCase):
    def test_generated_city_sections_match_verified_locations(self) -> None:
        self.assertEqual(len(CITY_DATA), 128)
        catalog = builder.catalogue((SITE / "index.html").read_text(encoding="utf-8"))
        videos = catalog[0]
        for family in (*builder.ROUTES, "cities"):
            for city in CITY_DATA:
                name = city["name"]
                path = builder.page_path(city, family)
                page = path.read_text(encoding="utf-8")
                section = event_section(page)
                self.assertEqual(section, builder.video_section(catalog, name, family), path)
                self.assertIn(name, re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)[1], path)
                heading = re.search(r'<h2 id="event-video-title">(.*?)</h2>', section)[1]
                players = re.findall(r'data-youtube-src="[^"]+/embed/([^?]+)\?', section)
                self.assertEqual(section.count('class="ashdod-video-frame"'), len(players), path)
                self.assertIn('<div class="home-video-strip"', section)
                local = [v["id"] for v in VIDEO_DATA.get(name, [])
                         if family == "cities" or family == v["event"] or
                         (family == "hena" and v["event"] == "engagement")]
                if local:
                    self.assertIn(name, heading, path)
                    self.assertTrue(set(players[:len(local)]).issubset(local), path)
                    if family == "cities":
                        self.assertEqual(players, local[:2], path)
                else:
                    self.assertIn("דוגמ", heading, path)
                    self.assertNotIn(name, heading, path)
                for key in players:
                    item = videos[key]
                    if family != "cities":
                        valid = {"hena", "engagement"} if family == "hena" else {family}
                        self.assertIn(item["event"], valid, path)
                    self.assertIn(item["city"], section.split('class="ashdod-video-list"')[0], path)
                for match in re.finditer(r'<(button|a) class="(?:youtube-facade|home-video-card)".*?</\1>', section, re.S):
                    block = unescape(match[0])
                    key = re.search(r'(?:/embed/|watch=)([\w-]+)', block)[1]
                    item = videos[key]
                    fields = re.findall(r'(?:aria-label|alt|data-youtube-title)="([^"]*)"', block)
                    self.assertEqual(len(fields), 3 if match[1] == "button" else 2, path)
                    for field in fields + [re.sub(r'<[^>]+>', '', block).strip()]:
                        self.assertEqual("דוגמה" in field, item["city"] != name, (path, key, field))
                        if item["city"]:
                            self.assertIn(item["city"], field, (path, key, field))
                    self.assertIn(f"/vi/{key}/", block)

    def test_local_first_and_out_of_town_examples_in_all_three_categories(self) -> None:
        for category, local_city, film in (
            ("wedding", "אשדוד", "lY5yt_Ja710"),
            ("wedding", "מעלה אדומים", "bJJyCNg_mmU"),
            ("wedding", "מודיעין", "56w3EG6TlTE"),
            ("hena", "מגדל העמק", "PRfKQ0N83lg"),
            ("hena", "מודיעין", "Lsa1A9bOL3U"),
            ("bar", "פתח תקווה", "72rSidemhT8"),
            ("bar", "ירושלים", "136tPMHRPek"),
        ):
            for city in (local_city, "יסוד המעלה", "מעלה אדומים"):
                data = next(c for c in CITY_DATA if c["name"] == city)
                page = builder.page_path(data, category).read_text(encoding="utf-8")
                section = event_section(page)
                if city == local_city:
                    self.assertEqual(re.search(r"/embed/([^?]+)", section)[1], film)
                else:
                    self.assertNotIn("אדמה " + city, section)
                for key in ("lY5yt_Ja710", "ZF6_Evuc2zY"):
                    block = next(m[0] for m in re.finditer(r'<(button|a) [^>]*>.*?</\1>', section, re.S) if key in m[0])
                    self.assertIn("אולמי אדמה, אשדוד", block)
                    self.assertEqual("דוגמה" in block, city != "אשדוד")
                for key in ("LGj52m0izMo", "EdenI-GUdv4"):
                    card = re.search(rf'watch={key}#.*?</a>', section)[0]
                    self.assertIn("דוגמה", card)
                    self.assertNotIn(city, card)

    def test_video_schema_and_gallery_tags_use_actual_venues(self) -> None:
        for slug in ("video", "video/dj-dati-hatuna-datit", "video/hatuna-haredit-adama-ashdod"):
            page = (SITE / slug / "index.html").read_text(encoding="utf-8")
            self.assertNotRegex(page, r"גאמוס,? ב?ירושלים")
            for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
                for obj in json.loads(raw).get("@graph", []):
                    if obj.get("@type") != "VideoObject":
                        continue
                    if obj["embedUrl"].endswith(("lY5yt_Ja710", "ZF6_Evuc2zY")):
                        self.assertIn("אשדוד", obj["name"])
                    if obj["embedUrl"].endswith(("ZvFHCfUDooU", "AegvOUQBcxE", "bJJyCNg_mmU", "dkdnjmXigek")):
                        self.assertNotIn("ירושלים", str(obj))

    def test_opening_and_adama_gallery_order(self) -> None:
        def players(page: str) -> list[str]:
            return re.findall(r'data-youtube-src="[^"]+/embed/([^?]+)\?', page)

        site = CITY_ROOT.parent
        home = (site / "index.html").read_text(encoding="utf-8")
        gallery = (site / "video/index.html").read_text(encoding="utf-8")
        adama = (site / "video/hatuna-haredit-adama-ashdod/index.html").read_text(encoding="utf-8")
        cards = re.findall(r'class="home-video-card" href="[^"]+watch=([^#]+)#', home)
        self.assertNotIn("מתוך החתונה של משה ורננה באולמי הרמוזו במודיעין.", home)
        self.assertEqual(players(home)[0], OPENING_VIDEO["id"])
        priority = ["ZF6_Evuc2zY", "lY5yt_Ja710", "ZvFHCfUDooU", "bJJyCNg_mmU"]
        self.assertEqual(cards[:4], priority)
        self.assertEqual(players(gallery), [OPENING_VIDEO["id"], *cards])
        self.assertEqual(len(set(players(gallery))), len(players(gallery)))
        captions = re.findall(r'<a class="home-video-card"[^>]*>.*?<span>(.*?)</span>', home, re.S)
        headings = re.findall(r'<article class="video-card">.*?<h3>(.*?)</h3>', gallery, re.S)
        for titles in (captions, headings):
            visible = [unescape(re.sub(r"<[^>]*>", "", title)).strip() for title in titles]
            self.assertEqual(len(visible), len(cards))
            self.assertNotIn("", visible)
            self.assertEqual(len(set(visible)), len(visible), "Every video needs a distinct caption")
        self.assertEqual(players(adama), ["lY5yt_Ja710", "ZF6_Evuc2zY"])
        gamos = (site / "video/dj-dati-hatuna-datit/index.html").read_text(encoding="utf-8")
        self.assertEqual(players(gamos)[:2], priority[2:])

        for path in site.rglob("*.html"):
            page = path.read_text(encoding="utf-8")
            intro, sep, strip = page.partition('<div class="home-video-strip"')
            if sep:
                shown = set(players(intro))
                links = re.findall(r'class="home-video-card" href="[^"]+watch=([^#]+)#', strip)
                self.assertEqual(links, [video for video in cards if video not in shown], path)

    def test_canonical_and_structured_city_data_remain_aligned(self) -> None:
        for city in CITY_DATA:
            page = (CITY_ROOT / city["slug"] / "index.html").read_text(encoding="utf-8")
            canonical = f'https://djatlantis.co.il/ערים/{city["slug"]}/'
            self.assertIn('<html lang="he" dir="rtl">', page)
            self.assertIn('<meta name="viewport" content="width=device-width, initial-scale=1">', page)
            self.assertIn('@media (max-width:760px)', page)
            self.assertIn(f'<link rel="canonical" href="{canonical}">', page)
            raw_schema = re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', page).group(1)
            graph = json.loads(unescape(raw_schema))["@graph"]
            served = [item["areaServed"] for item in graph if "areaServed" in item]
            self.assertTrue(served)
            self.assertEqual(set(served), {city["name"]})


if __name__ == "__main__":
    unittest.main()
