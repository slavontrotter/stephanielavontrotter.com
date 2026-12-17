import os

import pytest
from PIL import Image, ImageCms

from stephanietrotter_com.photos import PhotoLibrary

ORIENTATION, GPS, LATITUDE = 0x0112, 0x8825, 2


@pytest.fixture
def folders(tmp_path):
    originals, finished = tmp_path / "photos", tmp_path / "site"
    originals.mkdir()
    return originals, finished


def test_a_large_photo_is_made_in_two_sizes(folders):
    originals, finished = folders
    Image.new("RGB", (2000, 1000)).save(originals / "stage.jpg")

    photo = PhotoLibrary(originals, finished).get("stage")

    assert photo.srcset == "photos/stage-800.webp 800w, photos/stage-1600.webp 1600w"
    assert photo.src == "photos/stage-800.webp"
    assert photo.full == "photos/stage-1600.webp"
    assert (photo.width, photo.height) == (1600, 800)
    assert Image.open(finished / photo.src).size == (800, 400)
    assert Image.open(finished / photo.full).size == (1600, 800)


@pytest.mark.parametrize(("size", "widths"), [((400, 266), [400]), ((1210, 807), [800, 1210]), ((800, 1200), [800])])
def test_a_photo_is_never_enlarged(folders, size, widths):
    originals, finished = folders
    Image.new("RGB", size).save(originals / "small.jpg")

    photo = PhotoLibrary(originals, finished).get("small")

    assert sorted(Image.open(file).width for file in (finished / "photos").iterdir()) == widths
    assert (photo.width, photo.height) == size


def test_a_photo_the_camera_stored_sideways_comes_out_upright(folders):
    originals, finished = folders
    sideways = Image.new("RGB", (900, 600), "white")
    sideways.paste("black", (0, 0, 450, 600))
    exif = Image.Exif()
    exif[ORIENTATION] = 6
    sideways.save(originals / "sideways.jpg", exif=exif)

    photo = PhotoLibrary(originals, finished).get("sideways")

    assert (photo.width, photo.height) == (600, 900)
    upright = Image.open(finished / photo.full).convert("L")
    assert upright.getpixel((300, 100)) < 50 < 200 < upright.getpixel((300, 800))


def test_location_and_camera_data_are_left_out(folders):
    originals, finished = folders
    exif = Image.Exif()
    exif.get_ifd(GPS)[LATITUDE] = (45.0, 31.0, 12.0)
    Image.new("RGB", (900, 600)).save(originals / "tagged.jpg", exif=exif)
    assert Image.open(originals / "tagged.jpg").getexif().get_ifd(GPS)

    photo = PhotoLibrary(originals, finished).get("tagged")

    assert not Image.open(finished / photo.full).getexif()


def test_a_photo_in_unusual_colors_is_converted_to_standard_ones(folders):
    originals, finished = folders
    standard = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    red_means_blue = standard.replace(b"rXYZ", b"swap").replace(b"bXYZ", b"rXYZ").replace(b"swap", b"bXYZ")
    Image.new("RGB", (900, 600), "red").save(originals / "unusual.jpg", icc_profile=red_means_blue)

    made = Image.open(finished / PhotoLibrary(originals, finished).get("unusual").full)

    red, _, blue = made.convert("RGB").getpixel((10, 10))
    assert red < 40 and blue > 215
    assert "icc_profile" not in made.info


def test_a_missing_photo_is_named_along_with_the_closest_one(folders):
    originals, finished = folders
    Image.new("RGB", (900, 600)).save(originals / "sight-shadow-3193.jpg")

    with pytest.raises(LookupError, match="no photo called “sight-shadow-3139”.*Did you mean “sight-shadow-3193”"):
        PhotoLibrary(originals, finished).get("sight-shadow-3139")


def test_an_unchanged_photo_is_not_made_again(folders):
    originals, finished = folders
    Image.new("RGB", (900, 600)).save(originals / "spin.jpg")
    made = finished / PhotoLibrary(originals, finished).get("spin").full
    when = made.stat()
    made.write_bytes(b"left alone")
    os.utime(made, ns=(when.st_atime_ns, when.st_mtime_ns))

    PhotoLibrary(originals, finished).get("spin")

    assert made.read_bytes() == b"left alone"


@pytest.mark.parametrize("years", [1, -10], ids=["newer file", "older file"])
def test_a_replaced_photo_is_made_again(folders, years):
    originals, finished = folders
    original = originals / "spin.jpg"
    Image.new("RGB", (900, 600), "navy").save(original)
    made = finished / PhotoLibrary(originals, finished).get("spin").full

    taken = original.stat().st_mtime + years * 365 * 86400
    Image.new("RGB", (900, 600), "gold").save(original)
    os.utime(original, (taken, taken))
    PhotoLibrary(originals, finished).get("spin")

    assert Image.open(made).convert("RGB").getpixel((10, 10))[0] > 200
