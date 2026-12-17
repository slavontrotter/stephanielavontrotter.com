"""Photos: makes the sizes the site needs from the originals in photos/."""

import os
from dataclasses import dataclass
from difflib import get_close_matches
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

WIDTHS = (800, 1600)
ORIENTATION = 0x0112


@dataclass(frozen=True)
class Photo:
    src: str
    srcset: str
    full: str  # The largest size, for viewing full screen.
    width: int
    height: int


class PhotoLibrary:
    def __init__(self, source: Path, output: Path):
        self.output = output
        self._originals = {path.stem: path for path in source.iterdir() if not path.name.startswith(".")}

    def get(self, name: str) -> Photo:
        """Find a photo by its file name without the ending, and make its sizes if needed."""
        if name not in self._originals:
            closest = get_close_matches(name, self._originals, n=1)
            hint = f" Did you mean “{closest[0]}”?" if closest else ""
            raise LookupError(f"There's no photo called “{name}” in the photos folder.{hint}")

        original = self._originals[name]
        with Image.open(original) as image:
            width, height = image.size
            if image.getexif().get(ORIENTATION, 1) >= 5:  # Stored on its side.
                width, height = height, width

            widths = [size for size in WIDTHS if size < width] + [min(width, WIDTHS[-1])]
            made = {size: f"photos/{name}-{size}.webp" for size in dict.fromkeys(widths)}
            self._make(image, original, made)

        full = list(made)[-1]
        return Photo(
            src=next(iter(made.values())),
            srcset=", ".join(f"{address} {size}w" for size, address in made.items()),
            full=made[full],
            width=full,
            height=round(height * full / width),
        )

    def _make(self, image: Image.Image, original: Path, made: dict[int, str]) -> None:
        files = {size: self.output / address for size, address in made.items()}
        # Each size carries the date of the photo it was made from, so a replacement is noticed even if it's an older file.
        taken = original.stat().st_mtime_ns
        if all(file.exists() and file.stat().st_mtime_ns == taken for file in files.values()):
            return

        upright = standard_colors(ImageOps.exif_transpose(image))
        for size, file in files.items():
            file.parent.mkdir(parents=True, exist_ok=True)
            height = round(upright.height * size / upright.width)
            upright.resize((size, height), Image.Resampling.LANCZOS).save(file, quality=80)
            os.utime(file, ns=(taken, taken))


def standard_colors(image: Image.Image) -> Image.Image:
    """Convert from the photographer's color profile, if there is one, to the web's standard colors."""
    if profile := image.info.get("icc_profile"):
        image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(BytesIO(profile)), ImageCms.createProfile("sRGB"), outputMode="RGB")
        image.info.pop("icc_profile", None)
    return image.convert("RGB")
