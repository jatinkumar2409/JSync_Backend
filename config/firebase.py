import json
import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


def _read_multiline_env_json(variable_name: str):
    env_path = Path(".env")
    if not env_path.is_file():
        return None

    lines = env_path.read_text(encoding="utf-8").splitlines()
    prefix = f"{variable_name}="
    for index, line in enumerate(lines):
        if not line.startswith(prefix):
            continue

        raw_value = line[len(prefix):]
        for end_index in range(index + 1, len(lines) + 1):
            candidate = "\n".join(lines[index:end_index])
            candidate = candidate[len(prefix):].strip()

            if candidate.startswith(("'", '"')) and candidate[-1:] == candidate[0]:
                candidate = candidate[1:-1]

            try:
                value, _ = json.JSONDecoder().raw_decode(candidate)
            except json.JSONDecodeError:
                continue

            if isinstance(value, dict):
                return value
            break

    return None


def _get_service_account_info(service_account_key: str):
    try:
        service_account_info = json.loads(service_account_key)
    except json.JSONDecodeError:
        return None

    if not isinstance(service_account_info, dict):
        raise RuntimeError(
            "FIREBASE_SERVICE_ACCOUNT_KEY must contain a JSON object"
        )
    return service_account_info


def initialize_firebase():
    try:
        import firebase_admin
        from firebase_admin import credentials
    except ImportError as exc:
        raise RuntimeError(
            "firebase-admin is required to initialize Firebase"
        ) from exc

    try:
        return firebase_admin.get_app()
    except ValueError:
        pass

    service_account_key = os.getenv("FIREBASE_SERVICE_ACCOUNT_KEY")
    if not service_account_key:
        service_account_key = ""

    service_account_info = _get_service_account_info(service_account_key)
    if service_account_info is None:
        service_account_info = _read_multiline_env_json(
            "FIREBASE_SERVICE_ACCOUNT_KEY"
        )

    if service_account_info is None:
        if service_account_key and os.path.isfile(service_account_key):
            credential = credentials.Certificate(service_account_key)
        elif not service_account_key:
            raise RuntimeError(
                "FIREBASE_SERVICE_ACCOUNT_KEY is not configured"
            )
        else:
            raise RuntimeError(
                "FIREBASE_SERVICE_ACCOUNT_KEY must contain valid service account "
                "JSON or a path to a service account file"
            )
    else:
        credential = credentials.Certificate(service_account_info)

    return firebase_admin.initialize_app(credential)