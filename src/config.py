"""Параметры командной строки и их проверка."""

import argparse
import os
import re
from dataclasses import dataclass
from urllib.parse import urlparse

from errors import ConfigError
from semver import LATEST, is_valid_version

DEFAULT_REPO_URL = "https://index.crates.io"
MAX_NAME_LENGTH = 64
URL_SCHEMES = ("http", "https")
CRATE_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
TEST_NAME_RE = re.compile(r"[A-Z]+")


@dataclass(frozen=True)
class Config:
    """Настраиваемые пользователем параметры приложения."""

    package: str
    repo: str
    test_mode: bool
    version: str
    ascii_tree: bool
    reverse: bool = False
    mermaid: bool = False
    image: str = None
    show: bool = True
    all_features: bool = False


class Parser(argparse.ArgumentParser):
    """Парсер, сообщающий об ошибках исключением ConfigError."""

    def error(self, message):
        """Превратить ошибку argparse в ConfigError."""
        raise ConfigError(message)


def build_parser():
    """Создать парсер параметров командной строки."""
    parser = Parser(
        prog="depviz",
        description="Визуализатор графа зависимостей пакетов Cargo.")
    parser.add_argument(
        "-p", "--package", required=True,
        help="имя анализируемого пакета")
    parser.add_argument(
        "-r", "--repo", default=None,
        help="URL репозитория или путь к файлу тестового репозитория "
             f"(по умолчанию {DEFAULT_REPO_URL})")
    parser.add_argument(
        "-t", "--test-mode", action="store_true",
        help="режим работы с тестовым репозиторием")
    parser.add_argument(
        "-V", "--version", default=LATEST,
        help="версия пакета (по умолчанию последняя)")
    parser.add_argument(
        "-a", "--ascii-tree", action="store_true",
        help="вывести зависимости в виде ASCII-дерева")
    parser.add_argument(
        "-R", "--reverse", action="store_true",
        help="вывести обратные зависимости (кто зависит от пакета); "
             "только в тестовом режиме")
    parser.add_argument(
        "-A", "--all-features", action="store_true",
        help="включить все возможности пакета: в граф попадут все "
             "необязательные (optional) зависимости")
    parser.add_argument(
        "-m", "--mermaid", action="store_true",
        help="вывести описание графа на языке Mermaid")
    parser.add_argument(
        "-i", "--image", metavar="FILE.html",
        help="сохранить изображение графа в HTML и открыть в браузере")
    parser.add_argument(
        "--no-open", dest="show", action="store_false",
        help="не открывать изображение в браузере")
    return parser


def parse_args(argv):
    """Разобрать и проверить параметры, вернуть объект Config."""
    args = build_parser().parse_args(argv)
    repo = args.repo
    if repo is None and args.test_mode:
        raise ConfigError("в тестовом режиме нужно указать --repo PATH")
    config = Config(
        package=args.package,
        repo=repo or DEFAULT_REPO_URL,
        test_mode=args.test_mode,
        version=args.version,
        ascii_tree=args.ascii_tree,
        reverse=args.reverse,
        mermaid=args.mermaid,
        image=args.image,
        show=args.show,
        all_features=args.all_features)
    validate(config)
    return config


def validate(config):
    """Проверить значения параметров, при ошибке — ConfigError."""
    _validate_package(config.package, config.test_mode)
    if config.test_mode:
        _validate_test_repo_path(config.repo)
    else:
        _validate_url(config.repo)
    _validate_version(config.version)
    if config.image is not None and not config.image.endswith(".html"):
        raise ConfigError(
            f"файл изображения должен иметь расширение .html: "
            f"{config.image!r}")
    if config.all_features and config.test_mode:
        raise ConfigError(
            "--all-features не используется в тестовом режиме: "
            "в тестовом репозитории нет возможностей пакетов")
    if config.reverse and not config.test_mode:
        raise ConfigError(
            "обратные зависимости доступны только в тестовом режиме: "
            "для crates.io потребовался бы обход всего реестра")


def _validate_package(name, test_mode):
    """Проверить имя пакета по правилам Cargo или тестового режима."""
    if not name:
        raise ConfigError("имя пакета не может быть пустым")
    if test_mode:
        if not TEST_NAME_RE.fullmatch(name):
            raise ConfigError(
                f"в тестовом режиме имя пакета — большие латинские "
                f"буквы: {name!r}")
        return
    if len(name) > MAX_NAME_LENGTH:
        raise ConfigError(
            f"имя пакета длиннее {MAX_NAME_LENGTH} символов")
    if not CRATE_NAME_RE.fullmatch(name):
        raise ConfigError(f"недопустимое имя пакета Cargo: {name!r}")


def _validate_url(url):
    """Проверить URL репозитория."""
    parsed = urlparse(url)
    if parsed.scheme not in URL_SCHEMES or not parsed.netloc:
        raise ConfigError(
            f"URL репозитория должен начинаться с http:// или "
            f"https://: {url!r}")


def _validate_test_repo_path(path):
    """Проверить путь к файлу тестового репозитория."""
    if not os.path.exists(path):
        raise ConfigError(f"файл тестового репозитория не найден: {path}")
    if not os.path.isfile(path):
        raise ConfigError(f"путь не является файлом: {path}")


def _validate_version(version):
    """Проверить версию пакета: ``latest`` или SemVer."""
    if version != LATEST and not is_valid_version(version):
        raise ConfigError(
            f"версия должна быть вида X.Y.Z или {LATEST!r}: {version!r}")


def format_config(config):
    """Вернуть строки «ключ: значение» для всех параметров."""
    values = (
        ("package", config.package),
        ("repo", config.repo),
        ("test_mode", config.test_mode),
        ("version", config.version),
        ("ascii_tree", config.ascii_tree),
        ("reverse", config.reverse),
    )
    return [f"{key}: {_show(value)}" for key, value in values]


def _show(value):
    """Отформатировать значение параметра для вывода."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value
