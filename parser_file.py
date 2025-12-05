import io, os
def extract_text_from_file_or_text(content_bytes, filename):
    name = filename.lower()
    # if content_bytes is already text bytes, try decode
    try:
        text = content_bytes.decode('utf-8')
    except Exception:
        text = None
    if text and (name.endswith('.txt') or "\\n" in text[:1000]):
        return text
    # PDF
    if name.endswith('.pdf'):
        try:
            from pdfminer.high_level import extract_text_to_fp
            output_string = io.StringIO()
            extract_text_to_fp(io.BytesIO(content_bytes), output_string)
            return output_string.getvalue()
        except Exception:
            # fallback simple decode
            try:
                return content_bytes.decode('latin-1', errors='ignore')
            except Exception:
                return ""
    # DOCX
    if name.endswith('.docx') or name.endswith('.doc'):
        try:
            import docx
            doc = docx.Document(io.BytesIO(content_bytes))
            return "\\n".join([p.text for p in doc.paragraphs])
        except Exception:
            try:
                return content_bytes.decode('latin-1', errors='ignore')
            except Exception:
                return ""
    # fallback
    try:
        return content_bytes.decode('utf-8', errors='ignore')
    except Exception:
        return ""