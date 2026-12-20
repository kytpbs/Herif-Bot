import logging
import os
import re
from urllib.parse import urlparse

import aiohttp
import bs4
from dotenv import load_dotenv

from src.download_system.downloader import (
    VIDEO_RETURN_TYPE,
    AlternateVideoDownloader,
    DownloadFailedError,
    VideoDownloader,
    VideoFile,
    VideoFiles,
)

_LOGGER = logging.getLogger("downloaders.reddit")


load_dotenv()
_CANONICAL_PATH_REGEX = re.compile(
    r"^/(?:(?:r|u|user)/[^/]+/)?comments/([A-Za-z0-9]+)(?:/|$)"
)
_SHARE_PATH_REGEX = re.compile(r"^/(?:r|u|user)/[^/]+/s/([A-Za-z0-9]+)/?$")
_SHORT_PATH_REGEX = re.compile(r"^/([A-Za-z0-9]+)/?$")
API_URL_START = "https://rapidsave.com/info?url="

def _get_post_id(url: str) -> str | None:
    """Returns a cache ID for the post: the post ID, or `s_<share id>` for share links."""
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()

    if host == "redd.it":
        match = _SHORT_PATH_REGEX.match(parsed.path)
        return match.group(1) if match else None

    if host != "reddit.com" and not host.endswith(".reddit.com"):
        return None

    if match := _CANONICAL_PATH_REGEX.match(parsed.path):
        return match.group(1)
    if match := _SHARE_PATH_REGEX.match(parsed.path):
        # share IDs are a different namespace than post IDs, keep their cache files apart
        return f"s_{match.group(1)}"
    return None

def _get_highest_quality_url_list(html: str, url: str) -> list[str]:
    highest_quality_url_list: list[str] = []
    data = bs4.BeautifulSoup(html, "html.parser")

    download_buttons = data.find_all("div", class_="download-info")

    for index, button in enumerate(download_buttons):
        highest_quality_url_button = button.find("a")

        if not isinstance(highest_quality_url_button, bs4.element.Tag):
            _LOGGER.warning(
                "No highest quality url button found at index %d in URL: %s", index, url
            )
            continue

        highest_quality_url = highest_quality_url_button.get(
            "href"
        )  # Highest quality video url button

        if not isinstance(highest_quality_url, str):
            _LOGGER.error(
                "No highest quality url found at index %d in URL: %s", index, url
            )
            continue

        highest_quality_url_list.append(highest_quality_url)

    return highest_quality_url_list

def _get_title(html: str, url: str) -> str:
    data = bs4.BeautifulSoup(html, "html.parser")
    title = data.find("p", class_="m-2")

    if not isinstance(title, bs4.element.Tag):
        _LOGGER.warning("No title found in URL: %s", url)
        return "No title found"

    return title.text

class RedditAlternativeDownloader(AlternateVideoDownloader):
    @classmethod
    async def download_video_from_link(
        cls, url: str, path: str | None = None
    ) -> VIDEO_RETURN_TYPE:
        if path is None:
            path = os.path.join("downloads", "reddit")

        os.makedirs(path, exist_ok=True)

        specific_options = {
            "format": "best",  # for some reason twitter downloading in yt-dlp does not work with the same format as youtube
            "outtmpl": os.path.join(path, "%(id)s.%(ext)s"),
            "noplaylist": True,
            "default_search": "auto",
            "nooverwrites": True,
            "quiet": True,
        }

        return await cls._get_list_from_ydt(url, specific_options, path)

class RedditDownloader(VideoDownloader):
    @classmethod
    async def download_video_from_link(
        cls, url: str, path: str | None = None
    ) -> VIDEO_RETURN_TYPE:
        post_id = _get_post_id(url)
        if path is None:
            path = os.path.join("downloads", "reddit")

        try:
            async with (
                aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as session,
                session.get(API_URL_START + url) as response,
            ):
                response.raise_for_status()
                html = await response.text()
        except aiohttp.ClientError as e:
            _LOGGER.warning(
                "Downloading from 3'rd party failed due to error: %s, trying with alternative downloader",
                e,
                exc_info=True,
            )
            return await RedditAlternativeDownloader.download_video_from_link(
                url, path
            )

        if post_id is None:
            _LOGGER.error("No reddit post id found in URL: %s", url)
            raise DownloadFailedError(f"No reddit post id found in URL: {url}")

        download_urls = _get_highest_quality_url_list(html, url)
        title = _get_title(html, url)
        downloaded_file_paths = await cls._download_links(download_urls, path, post_id)

        attachment_list = [VideoFile(path) for path in downloaded_file_paths]

        if not attachment_list:
            _LOGGER.error(
                "No video was downloaded for this link, trying alternate downloader",
                exc_info=True,
            )
            return await RedditAlternativeDownloader.download_video_from_link(
                url, path
            )

        return VideoFiles(attachment_list, title)
