from faker_music import MusicProvider as BaseMusicProvider
from faker_music.instruments import instrument_list

_INSTRUMENTS_BY_CATEGORY: dict[str, list[str]] = {
    entry["category"].lower(): entry["instruments"]
    for entry in instrument_list
}


class MusicProvider(BaseMusicProvider):
    """Music provider supporting category-filtered instrument generation."""

    def music_instrument(self, category: str | None = None) -> str:
        """Return a musical instrument, optionally filtered by ``category``."""
        if category is None:
            return super().music_instrument()

        instruments = _INSTRUMENTS_BY_CATEGORY.get(category.lower())
        if instruments is None:
            raise ValueError(f"Unknown instrument category: {category!r}")
        return str(self.random_element(instruments))
