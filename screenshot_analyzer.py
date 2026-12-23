import io
import hashlib
from pathlib import Path


SUPPORTED_FORMATS = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".webp": "WEBP"
}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_DIMENSION = 12000


def validate_screenshot(file_bytes, filename="chart.png"):
    if not isinstance(file_bytes, (bytes, bytearray)):
        return {
            "status": "INVALID",
            "error": "Image content must be bytes."
        }

    file_bytes = bytes(file_bytes)
    extension = Path(str(filename)).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        return {
            "status": "INVALID",
            "error": "Unsupported image format.",
            "supported_formats": list(SUPPORTED_FORMATS.keys())
        }

    if not file_bytes:
        return {
            "status": "INVALID",
            "error": "Empty image file."
        }

    if len(file_bytes) > MAX_FILE_SIZE:
        return {
            "status": "INVALID",
            "error": "Image exceeds 10 MB size limit."
        }

    try:
        from PIL import Image

        image = Image.open(io.BytesIO(file_bytes))
        image.verify()

        image = Image.open(io.BytesIO(file_bytes))

        actual_format = image.format
        width, height = image.size

        if actual_format != SUPPORTED_FORMATS[extension]:
            return {
                "status": "INVALID",
                "error": "File extension does not match image format."
            }

        if width < 100 or height < 100:
            return {
                "status": "INVALID",
                "error": "Image resolution is too small."
            }

        if width > MAX_DIMENSION or height > MAX_DIMENSION:
            return {
                "status": "INVALID",
                "error": "Image dimensions exceed allowed limit."
            }

        return {
            "status": "VALID",
            "filename": Path(str(filename)).name,
            "format": actual_format,
            "width": width,
            "height": height,
            "file_size": len(file_bytes),
            "sha256": hashlib.sha256(file_bytes).hexdigest(),
            "source": "USER_SCREENSHOT",
            "vision_analysis": "NOT_CONNECTED",
            "warnings": [
                "Image validation completed.",
                "Visual AI analysis requires a connected vision model.",
                "No live market data was used."
            ]
        }

    except ImportError:
        return {
            "status": "DEPENDENCY_MISSING",
            "error": "Pillow is required for image validation."
        }

    except Exception:
        return {
            "status": "INVALID",
            "error": "Image could not be decoded or verified."
        }


def prepare_screenshot_analysis(file_bytes, filename="chart.png"):
    result = validate_screenshot(file_bytes, filename)

    if result.get("status") != "VALID":
        return result

    return {
        "status": "READY_FOR_VISION",
        "image": result,
        "analysis": {
            "trend": "PENDING_VISION",
            "candlestick_patterns": [],
            "support_resistance": [],
            "chart_patterns": [],
            "smc_ict": [],
            "entry": None,
            "stop_loss": None,
            "take_profit": [],
            "decision": "WAIT",
            "risk_level": "UNASSESSED"
        },
        "data_source": "SCREENSHOT_ONLY",
        "vision_provider": None,
        "message": (
            "Screenshot validated. Connect a vision model "
            "before generating visual trading analysis."
        )
    }
