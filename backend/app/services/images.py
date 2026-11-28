import io
import numpy as np
from PIL import Image


def png_bytes(slice_u8: np.ndarray, size: int | None = None) -> bytes:
    im = Image.fromarray(slice_u8.astype(np.uint8), mode="L")
    if size and max(im.size) != size:
        r = size / max(im.size); im = im.resize((max(1, round(im.width * r)), max(1, round(im.height * r))), Image.BILINEAR)
    buf = io.BytesIO(); im.save(buf, format="PNG", optimize=False)
    return buf.getvalue()
