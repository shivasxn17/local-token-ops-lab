import pytest
from cryptography.fernet import Fernet

from backend.app.models import TravelerProfile
from backend.app.profile_store import ProfileStoreError, load_profile, save_profile


def test_profile_is_saved_encrypted_and_loaded(tmp_path, monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    monkeypatch.setenv("TRAVEL_AGENT_ENCRYPTION_KEY", key)
    monkeypatch.setenv("TRAVEL_AGENT_DATA_DIR", str(tmp_path))
    profile = TravelerProfile(
        citizenship="Canadian",
        accessibility_needs="Step-free routes",
        health_notes="Avoid high altitude",
    )

    save_profile(profile)
    saved_file = tmp_path / "traveler-profile.enc"
    assert b"Canadian" not in saved_file.read_bytes()
    assert load_profile() == profile


def test_profile_requires_encryption_key(tmp_path, monkeypatch):
    monkeypatch.delenv("TRAVEL_AGENT_ENCRYPTION_KEY", raising=False)
    monkeypatch.setenv("TRAVEL_AGENT_DATA_DIR", str(tmp_path))

    with pytest.raises(ProfileStoreError, match="not configured"):
        save_profile(TravelerProfile())


def test_profile_rejects_wrong_encryption_key(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "TRAVEL_AGENT_ENCRYPTION_KEY", Fernet.generate_key().decode("ascii")
    )
    monkeypatch.setenv("TRAVEL_AGENT_DATA_DIR", str(tmp_path))
    save_profile(TravelerProfile(citizenship="Canadian"))
    monkeypatch.setenv(
        "TRAVEL_AGENT_ENCRYPTION_KEY", Fernet.generate_key().decode("ascii")
    )

    with pytest.raises(ProfileStoreError, match="Could not decrypt"):
        load_profile()
