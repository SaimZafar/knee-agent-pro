import { useEffect, useState } from "react";
import type { Plane } from "../../models/types";
import { sliceUrl } from "../../controllers/api";

/** <img> for an MRI slice; the request carries the auth header, so the image is loaded as a blob. */
export default function SliceImg({ examId, plane, index, size, alt, className }: { examId: number; plane: Plane; index: number; size?: number; alt?: string; className?: string }) {
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true; setFailed(false);
    sliceUrl(examId, plane, index, size).then((u) => live && setSrc(u)).catch(() => live && setFailed(true));
    return () => { live = false; };
  }, [examId, plane, index, size]);
  if (failed) return <div className={`img-placeholder ${className ?? ""}`}>slice unavailable</div>;
  return src ? <img className={className} src={src} alt={alt ?? `${plane} slice ${index}`} /> : <div className={`img-placeholder ${className ?? ""}`}>loading</div>;
}
