import json
import os
import tempfile
from pathlib import Path
from threading import Lock

from cryptography.fernet import Fernet, InvalidToken

from .models import TravelerProfile

_lock = Lock()


class ProfileStoreError(Exception):
    pass


def _cipher() -> Fernet:
    key = os.getenv("TRAVEL_AGENT_ENCRYPTION_KEY", "").strip()
    if not key:
        raise ProfileStoreError(
            "Encrypted profile storage is not configured. Set "
            "TRAVEL_AGENT_ENCRYPTION_KEY before saving a profile."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise ProfileStoreError(
            "TRAVEL_AGENT_ENCRYPTION_KEY is invalid; generate a Fernet key."
        ) from exc


def _profile_path() -> Path:
    data_dir = Path(os.getenv("TRAVEL_AGENT_DATA_DIR", "data")).expanduser()
    return data_dir / "traveler-profile.enc"


def load_profile() -> TravelerProfile | None:
    path = _profile_path()
    if not path.exists():
        return None

    cipher = _cipher()
    try:
        with _lock:
            plaintext = cipher.decrypt(path.read_bytes())
        return TravelerProfile.model_validate_json(plaintext)
    except InvalidToken as exc:
        raise ProfileStoreError(
            "Could not decrypt the saved profile. Check the encryption key."
        ) from exc
    except (OSError, ValueError) as exc:
        raise ProfileStoreError(f"Could not read the saved profile: {exc}") from exc


def save_profile(profile: TravelerProfile) -> None:
    cipher = _cipher()
    path = _profile_path()
    encrypted = cipher.encrypt(profile.model_dump_json().encode("utf-8"))
    temporary_path = None

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with _lock:
            with tempfile.NamedTemporaryFile(
                dir=path.parent, prefix=".profile-", delete=False
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                temporary_file.write(encrypted)
            os.replace(temporary_path, path)
    except OSError as exc:
        raise ProfileStoreError(f"Could not save the encrypted profile: {exc}") from exc
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def storage_configured() -> bool:
    return bool(os.getenv("TRAVEL_AGENT_ENCRYPTION_KEY", "").strip())
