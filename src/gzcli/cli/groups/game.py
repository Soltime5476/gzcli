"""Commands for interacting the games (CTF contests) on the remote ctf server"""

import hashlib
import tempfile
import zipfile
from pathlib import Path
from typing import Optional

import click
import yaml
from gzcli.api.assets import upload_files
from gzcli.api.edit import (
    add_challenge,
    add_challenge_flags,
    update_challenge_attachments,
    update_challenge_info,
)
from gzcli.api.models.edit import (
    AttachmentCreateModel,
    ChallengeInfoModel,
    ChallengeUpdateModel,
    FlagCreateModel,
)
from gzcli.cli.auth import APIProfile, require_existing_profile
from gzcli.cli.models import (
    ArchiveAttachment,
    ChallengeAttachment,
    ChallengeSpec,
    DynamicAttachmentDeployment,
    DynamicContainerDeployment,
    FileAttachment,
    RemoteAttachment,
    StaticAttachmentDeployment,
    StaticContainerDeployment,
)

require_game_id = click.option("-g", "--game-id", "game_id", type=int, required=True)


def _load_challenge_spec(challenge_path: Path) -> ChallengeSpec:
    spec_path = challenge_path / "challenge.yml"
    if not spec_path.is_file():
        spec_path = spec_path.with_suffix(".yaml")
    if not spec_path.is_file():
        raise click.ClickException(f"could not find challenge.yaml at {challenge_path}")

    spec_text = yaml.safe_load(spec_path.read_text())
    return ChallengeSpec.model_validate(spec_text)


def _build_archive(source_dir: Path, dest: Path) -> Path:
    entries: list[tuple[Path, str]] = []
    for child in source_dir.rglob("*"):
        if child.is_symlink():
            raise click.ClickException(
                f"symbolic links are not allowed in archive: {child}"
            )
        if not child.is_file():
            continue
        entries.append((child, child.relative_to(source_dir).as_posix()))

    if not entries:
        raise click.ClickException(
            f"no files found to include in archive {dest.name}"
        )

    with zipfile.ZipFile(dest, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path, arcname in sorted(entries, key=lambda item: item[1]):
            info = zipfile.ZipInfo(filename=arcname, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = file_path.stat().st_mode & 0o777
            info.external_attr = (0o100000 | mode) << 16
            zf.writestr(info, file_path.read_bytes())

    return dest


def _prepare_attachment(
    attachment: ChallengeAttachment, challenge_path: Path, archive_dir: Path
) -> tuple[AttachmentCreateModel, Optional[Path]]:
    match attachment:
        case RemoteAttachment(path=url):
            return AttachmentCreateModel(attachmentType="Remote", remoteUrl=url), None
        case FileAttachment(path=path):
            local_path = (challenge_path / path).resolve()
            if not local_path.is_file():
                raise click.ClickException(
                    f"attachment file not found: {local_path}"
                )
        case ArchiveAttachment(path=path, name=name):
            source_dir = (challenge_path / path).resolve()
            if not source_dir.is_dir():
                raise click.ClickException(
                    f"archive attachment directory not found: {source_dir}"
                )
            archive_dir.mkdir(parents=True, exist_ok=True)
            local_path = _build_archive(source_dir, archive_dir / name)

    with local_path.open("rb") as fp:
        file_hash = hashlib.file_digest(fp, "sha256").hexdigest()

    return (
        AttachmentCreateModel(attachmentType="Local", fileHash=file_hash),
        local_path,
    )


def _prepare_all_attachments(
    spec: ChallengeSpec, challenge_path: Path, tmp_dir: Path
) -> tuple[list[AttachmentCreateModel], list[Path]]:
    match spec.deployment:
        case StaticAttachmentDeployment(attachment=att):
            raw_attachments = [att]
        case StaticContainerDeployment(attachment=att) | DynamicContainerDeployment(
            attachment=att
        ):
            raw_attachments = [att] if att is not None else []
        case DynamicAttachmentDeployment(attachments=items):
            raw_attachments = [item.attachment for item in items]

    prepared: list[AttachmentCreateModel] = []
    files_to_upload: list[Path] = []
    seen_hashes: set[str] = set()

    for idx, att in enumerate(raw_attachments):
        model, local_path = _prepare_attachment(att, challenge_path, tmp_dir / str(idx))
        prepared.append(model)
        if local_path is not None and model.fileHash not in seen_hashes:
            seen_hashes.add(model.fileHash)
            files_to_upload.append(local_path)

    return prepared, files_to_upload


def _push_attachments_and_flags(
    profile: APIProfile,
    game_id: int,
    challenge_id: int,
    spec: ChallengeSpec,
    prepared_attachments: list[AttachmentCreateModel],
) -> None:
    match spec.deployment:
        case StaticAttachmentDeployment() | StaticContainerDeployment():
            if prepared_attachments:
                update_challenge_attachments(
                    profile, game_id, challenge_id, prepared_attachments[0]
                )
            add_challenge_flags(
                profile,
                game_id,
                challenge_id,
                [FlagCreateModel(flag=flag) for flag in spec.flag or []],
            )
        case DynamicContainerDeployment():
            if prepared_attachments:
                update_challenge_attachments(
                    profile, game_id, challenge_id, prepared_attachments[0]
                )
        case DynamicAttachmentDeployment(attachments=items):
            flag_models = [
                FlagCreateModel.from_attachment_model(item.flag, att_model)
                for item, att_model in zip(items, prepared_attachments, strict=True)
            ]
            add_challenge_flags(profile, game_id, challenge_id, flag_models)


@click.group()
def game():
    pass


@game.command()
@click.option("--title", required=True)
@click.option("--start-time", type=click.DateTime(), required=True)
@click.option("--end-time", type=click.DateTime(), required=True)
@require_existing_profile
def create(title: str, start_time: int, end_time: int, profile: APIProfile):
    """creates a new game on the remote CTF server"""
    raise click.ClickException("this command is currently unavailable")


@game.command()
@require_game_id
@require_existing_profile
def get(game_id: int, profile: APIProfile):
    """\b
    retreives game info from the remote CTF server.
    """
    pass


@game.command("push-challenge")
@click.argument(
    "challenge_path",
    type=click.Path(exists=True, file_okay=False, resolve_path=True, path_type=Path),
)
@require_game_id
@require_existing_profile
def push_challenge(game_id: int, challenge_path: Path, profile: APIProfile):
    """\b
    push a challenge to the remote CTF server.
    use `gz list-challenge-categories` to see the full list of challenge categories.
    use `gz list-challenge-types` to see the full list of challenge types.
    """
    challenge_path = challenge_path.resolve()
    spec = _load_challenge_spec(challenge_path)

    with tempfile.TemporaryDirectory() as tmp:
        # Phase 1: validate files and build archives locally before mutating the server
        prepared_attachments, files_to_upload = _prepare_all_attachments(
            spec, challenge_path, Path(tmp)
        )

        # Phase 2: upload assets and create/configure the challenge remotely
        if files_to_upload:
            upload_files(profile, files_to_upload)

        add_challenge_body = ChallengeInfoModel(
            title=spec.title,
            type=spec.deployment.deploymentType,
            category=spec.category,
        )
        resp = add_challenge(profile, game_id, add_challenge_body)
        challenge_id = resp.id

        # do not set isEnabled to true in this step as there is no flag yet
        update_challenge_info(
            profile, game_id, challenge_id, spec.serialize_update_request()
        )
        _push_attachments_and_flags(
            profile, game_id, challenge_id, spec, prepared_attachments
        )

        if not spec.hidden:
            update_challenge_info(
                profile, game_id, challenge_id, ChallengeUpdateModel(isEnabled=True)
            )

    challenge_endpoint = profile.make_endpoint(
        f"/admin/games/{game_id}/challenges/{challenge_id}"
    )
    click.echo("[+] challenge pushed successfully")
    click.echo(f"[+] access the challenge at {challenge_endpoint}")


# @game.command("upload-assets")
# @require_existing_profile
# @click.argument("files", type=click.Path(exists=True, dir_okay=False, path_type=Path), nargs=-1)
# def upload_assets(files: tuple[Path], profile: APIProfile):
#     from gzcli.api.assets import upload_file
#     upload_file(profile, files)
