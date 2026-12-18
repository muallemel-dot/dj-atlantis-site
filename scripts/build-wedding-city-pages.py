"""Use the current static pages, never clone Ashdod over their city-specific content."""

from city_videos import rebuild


if __name__ == "__main__":
    rebuild(("wedding",))
