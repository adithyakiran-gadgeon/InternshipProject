from app.core.runtime_settings import get_storage_mode


def upload_file(file_bytes: bytes, content_type: str, extension: str) -> str:
    if get_storage_mode() == "local":
        from app.services import local_storage
        return local_storage.upload_file(file_bytes, content_type, extension)
    from app.services import s3_service
    return s3_service.upload_file(file_bytes, content_type, extension)


def download_file(key: str) -> bytes:
    if get_storage_mode() == "local":
        from app.services import local_storage
        return local_storage.download_file(key)
    from app.services import s3_service
    return s3_service.download_file(key)


def delete_file(key: str) -> None:
    if get_storage_mode() == "local":
        from app.services import local_storage
        local_storage.delete_file(key)
    else:
        from app.services import s3_service
        s3_service.delete_file(key)
