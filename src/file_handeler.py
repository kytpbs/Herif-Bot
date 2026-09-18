import logging
import shutil
from asyncio import Lock
from pathlib import Path

import discord
from discord import Attachment, File, Message

from Constants import ATTACHMENT_DOWNLOAD_PATH

deleted_messages_lock = Lock()
logger = logging.getLogger("file_handeler")


def get_deleted_messages_lock():
    return deleted_messages_lock


def _get_file_path_of_attachment(attachment: Attachment) -> Path:
    """Returns the path to the file of the attachment.

    WARNING: This function does not check if the file exists. and returns the expected path.
    """
    return ATTACHMENT_DOWNLOAD_PATH / (
        str(attachment.id) + "." + attachment.filename.split(".")[-1]
    )


async def download_all_attachments(message: Message):
    async with deleted_messages_lock:
        for attachment in message.attachments:
            file_path = _get_file_path_of_attachment(attachment)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            await _download_file(attachment, file_path)


async def _download_file(attachment: Attachment, file_path: Path):
    error: Exception | None = None
    # Maybe use aiofiles here? since discord.py seems to be using sync file operations
    try:
        logger.debug(
            "Downloading file '%s' at url '%s'", attachment.filename, attachment.url
        )
        _ = await attachment.save(file_path)
        return
    except discord.NotFound:
        # This probably would never happen since we are downloading it the moment it is sent
        try:
            logger.debug(
                "Downloading file '%s' at url '%s'",
                attachment.filename,
                attachment.proxy_url,
            )
            _ = await attachment.save(file_path, use_cached=True)
            return
        except (discord.NotFound, discord.HTTPException) as e:
            error = e
    except discord.HTTPException as e:
        error = e
    logger.error("Couldn't download file %s got error: %s", attachment.url, error)


def get_deleted_attachment(attachment: Attachment) -> File | None:
    file_path = _get_file_path_of_attachment(attachment)
    if file_path.exists():
        return File(
            file_path,
            filename=attachment.filename,
            spoiler=attachment.is_spoiler(),
        )
    return None


async def delete_saved_attachments():
    async with deleted_messages_lock:
        logger.info("Deleting saved attachments!")
        shutil.rmtree(
            ATTACHMENT_DOWNLOAD_PATH,
            ignore_errors=True,
            onerror=logger.error,
        )
        logger.debug("Deleted saved attachments")
