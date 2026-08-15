import base64
import io

import qrcode


def generate_qr_base64(url: str) -> str:
    """Returns a data-URI-ready base64 PNG for the given URL."""
    img = qrcode.make(url, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"
