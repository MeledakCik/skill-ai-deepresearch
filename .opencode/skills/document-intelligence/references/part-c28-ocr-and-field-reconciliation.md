## C28. OCR and field reconciliation

Sample pages by layout, scan quality, script and table density. Record original page numbering and coordinate transforms for crop, rotation and deskew. Compare extracted text order against the image. Deduplicate overlapping OCR and text layers. Preserve merged cells, repeated headings, units and continuation rows.

Return one record per field with document ID, page, region, raw value, normalized value, method and review reason. Keep IDs as strings. Resolve dates and decimal separators only with evidence. Match line sums to the printed subtotal using explicit rounding. For a blurred currency digit, return null and the bounding region even if arithmetic suggests a plausible value.

Measure exact field match and review workload on a separate annotated sample by layout. Inspect failures, suppress unrelated personal data and limit retained crops. Document any pages that could not be read.

[Tesseract image quality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
