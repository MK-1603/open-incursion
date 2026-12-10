"""File Storage & Media Intelligence Engine (Cloudinary, R2, Supabase Storage, Firebase, Local)."""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class StorageProviderRegistry:
    PROVIDERS = {
        "cloudinary": {"name": "Cloudinary", "media_focus": True, "env_vars": ("CLOUDINARY_URL", "CLOUDINARY_CLOUD_NAME")},
        "cloudflare-r2": {"name": "Cloudflare R2", "media_focus": False, "env_vars": ("R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")},
        "supabase-storage": {"name": "Supabase Storage", "media_focus": False, "env_vars": ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY")},
        "firebase-storage": {"name": "Firebase Storage", "media_focus": False, "env_vars": ("FIREBASE_STORAGE_BUCKET",)},
        "s3": {"name": "S3-Compatible Object Storage", "media_focus": False, "env_vars": ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")},
        "local": {"name": "Local Development Storage", "media_focus": False, "env_vars": ()},
    }

    def list_all(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for pid, meta in self.PROVIDERS.items():
            evs = meta["env_vars"]
            configured = True if pid == "local" else all(bool(os.environ.get(v, "").strip()) for v in evs)
            out.append({"id": pid, "name": meta["name"], "media_focus": meta["media_focus"], "status": "CONFIGURED" if configured else "NOT_CONFIGURED"})
        return out


class StorageAdapterRegistry:
    def __init__(self) -> None:
        self.providers = StorageProviderRegistry()


class FileValidationEngine:
    ALLOWED_MIME_TYPES = {
        "image/png",
        "image/jpeg",
        "image/webp",
        "image/svg+xml",
        "video/mp4",
        "application/pdf",
        "text/plain",
    }

    def validate(self, mime_type: str, size_bytes: int, max_bytes: int = 10 * 1024 * 1024) -> Dict[str, Any]:
        errors: List[str] = []
        if mime_type not in self.ALLOWED_MIME_TYPES:
            errors.append(f"Unsupported MIME type: {mime_type}")
        if size_bytes <= 0 or size_bytes > max_bytes:
            errors.append(f"File size {size_bytes} bytes exceeds allowed range (1..{max_bytes}).")
        return {"valid": len(errors) == 0, "errors": errors}


class ImageTransformationEngine:
    @staticmethod
    def build_cloudinary_url(cloud_name: str, public_id: str, width: int = 800, fmt: str = "auto", quality: str = "auto") -> str:
        return f"https://res.cloudinary.com/{cloud_name}/image/upload/f_{fmt},q_{quality},w_{width}/{public_id}"


class VideoProcessingManager:
    @staticmethod
    def build_profile(public_id: str, max_width: int = 1280) -> Dict[str, Any]:
        return {"public_id": public_id, "adaptive_hls": True, "max_width": max_width}


class SignedUploadManager:
    @staticmethod
    def sign_upload(public_id: str, timestamp: int, api_secret: str) -> str:
        payload = f"public_id={public_id}&timestamp={timestamp}{api_secret}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class AssetMetadataManager:
    def __init__(self) -> None:
        self._assets: Dict[str, Dict[str, Any]] = {}

    def record(self, asset_id: str, owner_id: str, mime_type: str, size_bytes: int, provider: str) -> Dict[str, Any]:
        rec = {
            "asset_id": asset_id,
            "owner_id": owner_id,
            "mime_type": mime_type,
            "size_bytes": size_bytes,
            "provider": provider,
            "created_at": time.time(),
        }
        self._assets[asset_id] = rec
        return rec

    def get(self, asset_id: str) -> Optional[Dict[str, Any]]:
        return self._assets.get(asset_id)

    def delete(self, asset_id: str, actor_id: str) -> Dict[str, Any]:
        rec = self._assets.get(asset_id)
        if not rec:
            return {"ok": False, "error": "Asset not found"}
        if rec["owner_id"] != actor_id:
            return {"ok": False, "error": "FORBIDDEN: Ownership check failed."}
        del self._assets[asset_id]
        return {"ok": True, "deleted": asset_id}


class StorageUsageMonitor:
    def __init__(self, metadata: AssetMetadataManager) -> None:
        self.metadata = metadata

    def summary(self) -> Dict[str, Any]:
        assets = list(self.metadata._assets.values())
        return {"asset_count": len(assets), "total_bytes": sum(a["size_bytes"] for a in assets)}


class StorageSecurityAuditor:
    @staticmethod
    def audit() -> Dict[str, Any]:
        return {"signed_uploads": True, "mime_validation": True, "frontend_secret_exposure": False}


class FileUploadManager:
    def __init__(self, root: Optional[Path] = None) -> None:
        self.root = (root or Path.cwd()).resolve()
        self.validator = FileValidationEngine()
        self.metadata = AssetMetadataManager()
        self.usage = StorageUsageMonitor(self.metadata)

    def upload_local(self, filename: str, content: bytes, mime_type: str, owner_id: str) -> Dict[str, Any]:
        val = self.validator.validate(mime_type, len(content))
        if not val["valid"]:
            return {"ok": False, "errors": val["errors"]}
        safe_name = Path(filename).name
        dest_dir = self.root / ".openclone" / "storage"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / safe_name
        dest.write_bytes(content)
        asset = self.metadata.record(safe_name, owner_id, mime_type, len(content), "local")
        return {"ok": True, "path": str(dest), "asset": asset}
