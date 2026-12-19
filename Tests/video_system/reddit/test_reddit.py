import os
import shutil

import pytest

from Tests.video_system.download_tester import DownloadTester
from src.download_system.downloaders.reddit import RedditDownloader

DOWNLOAD_PATH = os.path.join("Tests", "video_system", "reddit", "downloads")
SHOULD_BE_FILES_PATH = os.path.join("Tests", "video_system", "reddit")

# direct post link
TEST_POST_1 = "https://www.reddit.com/r/accelerate/comments/1yk9hqh/agi_is_here/"
# share link to the same post
TEST_POST_2 = "https://www.reddit.com/r/accelerate/s/ao8K7gJ6jS"


class TestRedditDownloader(DownloadTester):
    @pytest.fixture(autouse=True)
    def remove_all_cache(self):
        os.makedirs(DOWNLOAD_PATH, exist_ok=True)
        shutil.rmtree(DOWNLOAD_PATH, ignore_errors=True)
        yield
        # delete the downloads folder after the test.
        assert os.path.exists(DOWNLOAD_PATH)
        shutil.rmtree(DOWNLOAD_PATH, ignore_errors=True)

    async def test_reddit_post_link_download(self):
        videos = await RedditDownloader.download_video_from_link(
            TEST_POST_1, path=DOWNLOAD_PATH
        )
        should_be_path = os.path.join(SHOULD_BE_FILES_PATH, "should_be_0.mp4")

        self.download_single_video_test(videos, should_be_path)

    async def test_reddit_share_link_download(self):
        videos = await RedditDownloader.download_video_from_link(
            TEST_POST_2, path=DOWNLOAD_PATH
        )
        should_be_path = os.path.join(SHOULD_BE_FILES_PATH, "should_be_0.mp4")

        self.download_single_video_test(videos, should_be_path)
