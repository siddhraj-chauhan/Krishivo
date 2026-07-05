from typing import BinaryIO, Protocol


class Storage(Protocol):
    async def upload_file(
        self,
        bucket_name: str,
        object_name: str,
        data: BinaryIO,
        length: int,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload a file to object storage and return its public/private access URL."""
        ...

    async def download_file(self, bucket_name: str, object_name: str) -> BinaryIO:
        """Retrieve a file from object storage as a binary stream."""
        ...

    async def delete_file(self, bucket_name: str, object_name: str) -> None:
        """Remove a file from object storage."""
        ...
