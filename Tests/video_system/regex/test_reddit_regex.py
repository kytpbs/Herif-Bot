import pytest

from src.download_system.downloaders.reddit import RedditDownloader, _get_post_id # pyright: ignore[reportPrivateUsage]
from Tests.video_system.regex.test_regex_base import TestDownloaderRegex

POST_LINK = "https://www.reddit.com/r/accelerate/comments/1yk9hqh/agi_is_here/"
SHARE_LINK = "https://www.reddit.com/r/accelerate/s/ao8K7gJ6jS"


class TestRedditRegex(TestDownloaderRegex):
    @pytest.fixture(autouse=True)
    def setup_class(self):
        super().setup(RedditDownloader)

    def test_post_link(self):
        assert self.check_link(POST_LINK)

    def test_share_link(self):
        assert self.check_link(SHARE_LINK)

    def test_extra_text_link(self):
        assert self.check_link(f"Dude check this out: {POST_LINK}")
        assert self.check_link(f"Dude check this out: {SHARE_LINK}")

    def test_non_link(self):
        assert not self.check_link("This is not a link")

    def test_not_supported_link(self):
        assert not self.check_link("Check this out: https://facebook.com/1234")
        assert not self.check_link("https://notreddit.com/r/accelerate/comments/1yk9hqh/")

    def test_different_type_links(self):
        assert not self.check_link("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        assert not self.check_link("https://x.com/MIT_CSAIL/status/1363172815315214336")


class TestRedditPostId:
    def test_post_link(self):
        assert _get_post_id(POST_LINK) == "1yk9hqh"

    def test_share_link(self):
        assert _get_post_id(SHARE_LINK) == "ao8K7gJ6jS"

    def test_no_id(self):
        assert _get_post_id("https://www.reddit.com/r/accelerate/") is None
