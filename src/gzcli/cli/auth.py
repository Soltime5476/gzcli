from pathlib import Path

import click
import yaml
from gzcli.api import APIProfile, GZClient
from gzcli.cli.config import PROFILES_PATH


def _load_profiles(fp: Path) -> dict:
    obj = yaml.safe_load(fp.read_text() if fp.is_file() else "")
    return obj if obj is not None else {}


def _save_edited_profiles(profiles: dict, fp: Path) -> None:
    fp.write_text(yaml.safe_dump(profiles) if profiles else "")


def _get_valid_client(ctx: click.Context, option, profile_name: str) -> GZClient:
    all_profiles = _load_profiles(PROFILES_PATH)
    if profile_name not in all_profiles:
        raise click.BadParameter(f"profile {profile_name} does not exist")
    profile_obj = {**all_profiles[profile_name], "name": profile_name}
    client = GZClient(APIProfile.from_dict(profile_obj))
    ctx.call_on_close(client.close)
    return client


require_client = click.option(
    "--profile",
    "client",
    default="default",
    required=True,
    callback=_get_valid_client,
    help='the profile to use to connect to ctf server, "default" if unspecified',
)
