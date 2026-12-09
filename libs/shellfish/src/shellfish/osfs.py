# -*- coding: utf-8 -*-
"""Os specific filesystem utils/operations"""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import suppress
from os import makedirs, path, symlink, unlink
from typing import TYPE_CHECKING

from shellfish import batman

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = (
    "LIN",
    "WIN",
    "OsFsAbc",
)


class OsFsAbc(ABC):  # pragma: nocov
    """Abstract base class for OS-specific symlink operations

    Implemented by [LIN][shellfish.osfs.LIN] (linux/mac) and
    [WIN][shellfish.osfs.WIN] (windows); all members are static methods, so the
    subclasses are used as namespaces rather than instantiated.
    """

    @staticmethod
    @abstractmethod
    def link_dir(linkpath: str, targetpath: str, *, exist_ok: bool = False) -> None:
        """Make a directory symlink

        Args:
            linkpath: Path to the link to be made
            targetpath: Path to the target of the link to be made
            exist_ok: Allow the link to already exist

        """
        ...

    @staticmethod
    @abstractmethod
    def link_dirs(
        link_target_tuples: list[tuple[str, str]], *, exist_ok: bool = False
    ) -> None:
        """Make multiple directory symlinks

        Args:
            link_target_tuples: Iterable of `(link, target)` tuples
            exist_ok: Allow the links to already exist

        """
        ...

    @staticmethod
    @abstractmethod
    def link_file(linkpath: str, targetpath: str, *, exist_ok: bool = False) -> None:
        """Make a file symlink

        Args:
            linkpath: Path to the link to be made
            targetpath: Path to the target of the link to be made
            exist_ok: Allow the link to already exist

        """
        ...

    @staticmethod
    @abstractmethod
    def link_files(
        link_target_tuples: list[tuple[str, str]], *, exist_ok: bool = False
    ) -> None:
        """Make multiple file symlinks

        Args:
            link_target_tuples: Iterable of `(link, target)` tuples
            exist_ok: Allow the links to already exist

        """
        ...

    @staticmethod
    @abstractmethod
    def unlink_dir(link: str) -> None:
        """Unlink a directory symlink

        Args:
            link: Path to the symlink

        """
        ...

    @staticmethod
    @abstractmethod
    def unlink_dirs(links: Iterable[str]) -> None:
        """Unlink multiple directory symlinks

        Args:
            links: Iterable of paths to symlinks

        """
        ...

    @staticmethod
    @abstractmethod
    def unlink_file(link: str) -> None:
        """Unlink a file symlink

        Args:
            link: Path to the symlink

        """
        ...

    @staticmethod
    @abstractmethod
    def unlink_files(links: Iterable[str]) -> None:
        """Unlink multiple file symlinks

        Args:
            links: Iterable of paths to symlinks

        """
        ...


# =============================================================================
# /\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/
# =============================================================================
#  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\
# /  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \
# =============================================================================
# \/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\/\
# =============================================================================


class LIN(OsFsAbc):  # pragma: nocov
    """Linux (and Mac) shell commands/methods container"""

    @staticmethod
    def link_dir(linkpath: str, targetpath: str, *, exist_ok: bool = False) -> None:
        """Make a directory symlink

        Args:
            linkpath: Path to the link to be made
            targetpath: Path to the target of the link to be made
            exist_ok: Allow link to exist

        """
        try:
            symlink(targetpath, linkpath)
        except FileExistsError as fee:
            if not exist_ok:
                raise fee

    @staticmethod
    def link_dirs(
        link_target_tuples: list[tuple[str, str]], *, exist_ok: bool = False
    ) -> None:
        """Make multiple directory symlinks

        Args:
            link_target_tuples: Iterable of tuples of the form: (link, target)
                or a dictionary mapping with key => value pairs of the form
                link => target.
            exist_ok: Allow link to exist

        """
        for link, target in link_target_tuples:
            LIN.link_dir(link, target, exist_ok=exist_ok)

    @staticmethod
    def link_file(linkpath: str, targetpath: str, *, exist_ok: bool = False) -> None:
        """Make a file symlink

        Args:
            linkpath: Path to the link to be made
            targetpath: Path to the target of the link to be made
            exist_ok: Allow links to already exist

        """
        makedirs(path.split(linkpath)[0], exist_ok=True)
        try:
            symlink(targetpath, linkpath)
        except FileExistsError as fee:
            if not exist_ok:
                raise fee

    @staticmethod
    def link_files(
        link_target_tuples: list[tuple[str, str]], *, exist_ok: bool = False
    ) -> None:
        """Make multiple file symlinks

        Args:
            exist_ok: Allow links to already exist
            link_target_tuples: Iterable of tuples of the form: (link, target)
                or a dictionary mapping with key => value pairs of the form
                link => target.

        """
        for link, target in link_target_tuples:
            LIN.link_file(link, target, exist_ok=exist_ok)

    @staticmethod
    def unlink_dir(link: str) -> None:
        """Unlink a directory symlink given a path to the symlink

        Args:
            link: path to the symlink

        """
        unlink(str(link))

    @staticmethod
    def unlink_dirs(links: Iterable[str]) -> None:
        """Unlink directory symlinks given the paths the links

        Args:
            links: Iterable of paths to links

        """
        for link in links:
            LIN.unlink_dir(link)

    @staticmethod
    def unlink_file(link: str) -> None:
        """Unlink a file symlink given a path to the symlink

        Args:
            link: path to the symlink

        """
        unlink(str(link))

    @staticmethod
    def unlink_files(links: Iterable[str]) -> None:
        """Unlink directory symlinks given the paths the links

        Args:
            links: Iterable of paths to links

        """
        for link in links:
            LIN.unlink_file(link)


class WIN(OsFsAbc):  # pragma: nocov
    """Windows shell commands/methods container"""

    _MAX_CMD_LENGTH: int = 8192

    @staticmethod
    def link_dir(linkpath: str, targetpath: str, *, exist_ok: bool = False) -> None:
        """Make a directory symlink

        Args:
            linkpath: Path to the link to be made
            targetpath: Path to the target of the link to be made
            exist_ok: If True, do not raise an exception if the link exists

        """
        makedirs(path.split(linkpath)[0], exist_ok=True)
        try:
            symlink(targetpath, linkpath, target_is_directory=True)
        except OSError:
            batman.MKLINK(
                linkpath,
                targetpath,
                D=True,
            )

    @staticmethod
    def link_dirs(
        link_target_tuples: list[tuple[str, str]], *, exist_ok: bool = False
    ) -> None:
        """Make multiple directory symlinks

        Args:
            link_target_tuples: Iterable of tuples of the form: (link, target)
                or a dictionary mapping with key => value pairs of the form
                link => target.
            exist_ok: If True, do not raise an exception if the link(s) exist

        """
        try:
            for link, target in link_target_tuples:
                WIN.link_dir(link, target, exist_ok=exist_ok)
        except OSError:
            args = [
                batman.MKLINK_ARGS(link, target, D=True)
                for link, target in link_target_tuples
                if WIN._check_link_target_dirs(link, target)
            ]
            batman.run_cmds_as_bat_file(commands=[" ".join(el) for el in args])

    @staticmethod
    def link_file(linkpath: str, targetpath: str, *, exist_ok: bool = False) -> None:
        """Make a file symlink

        Args:
            linkpath: Path to the link to be made
            targetpath: Path to the target of the link to be made
            exist_ok: If True, don't raise an exception if the link exists

        """
        try:
            symlink(targetpath, linkpath)
        except OSError:
            makedirs(path.split(linkpath)[0], exist_ok=True)
            batman.MKLINK(
                linkpath,
                targetpath,
            )

    @staticmethod
    def link_files(
        link_target_tuples: list[tuple[str, str]], *, exist_ok: bool = False
    ) -> None:
        """Make multiple file symlinks

        Args:
            link_target_tuples: Iterable of tuples of the form: (link, target)
                or a dictionary mapping with key => value pairs of the form
                link => target.
            exist_ok: If True, don't raise an exception if the link exists

        """
        try:
            for link, target in link_target_tuples:
                WIN.link_file(link, target, exist_ok=exist_ok)
        except OSError:
            link_target_tuples = list(link_target_tuples)
            _args = [
                batman.MKLINK_ARGS(link, target, D=False)
                for link, target in link_target_tuples
                if WIN._check_link_target_files(link, target)
            ]
            batman.run_cmds_as_bat_file(commands=[" ".join(el) for el in _args])

    @staticmethod
    def unlink_dir(link: str) -> None:
        """Unlink a directory symlink given a path to the symlink

        Args:
            link: path to the symlink

        """
        try:
            unlink(link)
        except OSError:
            batman.RD(link)

    @staticmethod
    def unlink_dirs(links: Iterable[str]) -> None:
        """Unlink directory symlinks given the paths the links

        Args:
            links: Iterable of paths to links

        """
        try:
            for link in links:
                WIN.unlink_dir(link)
        except OSError:
            batman.run_cmds_as_bat_file(
                commands=[batman.RD_ARGS(link) for link in links]
            )

    @staticmethod
    def unlink_file(link: str) -> None:
        """Unlink a file symlink given a path to the symlink

        Args:
            link: path to the symlink

        """
        try:
            unlink(link)
        except OSError:
            batman.DEL(link)

    @staticmethod
    def unlink_files(links: Iterable[str]) -> None:
        """Unlink directory symlinks given the paths the links

        Args:
            links: Iterable of paths to links

        """
        try:
            for link in links:
                WIN.unlink_file(link)
        except OSError:
            batman.run_cmds_as_bat_file(
                [batman.DEL_ARGS(link) for link in links],
            )

    @staticmethod
    def _check_link_target_files(link: str, target: str) -> bool:
        """Check for valid symbolic link to specified target file"""
        link = str(link)
        target = str(target)
        if not path.exists(target):
            return False
        try:
            makedirs(path.split(link)[0], exist_ok=True)
        except OSError:
            return False
        return True

    @staticmethod
    def _check_link_target_dirs(link: str, target: str) -> bool:
        """Check for valid symbolic link to specified target directory"""
        link = str(link)
        target = str(target)
        if path.isdir(target):
            with suppress(OSError):
                makedirs(path.split(link)[0], exist_ok=True)
        return True
