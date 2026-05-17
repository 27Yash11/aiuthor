"""
PDF export utility.

Converts a DOCX file to PDF using docx2pdf (requires Microsoft Word on Windows,
or LibreOffice on Linux/Mac).

Usage:
    from utils.pdf_export import export_to_pdf
    export_to_pdf("outputs/test_a_personal_finance.docx")
    # → outputs/test_a_personal_finance.pdf
"""

import os


def export_to_pdf(docx_path: str, pdf_path: str = None) -> str:
    """
    Convert a DOCX file to PDF.

    Args:
        docx_path: Path to the input .docx file
        pdf_path:  Optional explicit output path. If None, replaces .docx with .pdf

    Returns:
        Path to the generated PDF file

    Raises:
        ImportError: if docx2pdf is not installed
        FileNotFoundError: if docx_path does not exist
        RuntimeError: if conversion fails
    """
    if not os.path.exists(docx_path):
        raise FileNotFoundError(f"DOCX not found: {docx_path}")

    if pdf_path is None:
        pdf_path = docx_path.replace(".docx", ".pdf")

    try:
        from docx2pdf import convert
        convert(docx_path, pdf_path)
        print(f"PDF saved: {pdf_path}")
        return pdf_path

    except ImportError:
        raise ImportError(
            "docx2pdf is not installed. Run: pip install docx2pdf\n"
            "On Linux/Mac, LibreOffice must also be installed."
        )
    except Exception as e:
        raise RuntimeError(f"PDF conversion failed: {e}")


def export_all_outputs_to_pdf(outputs_dir: str = "outputs") -> list:
    """
    Convert all .docx files in the outputs directory to PDF.

    Returns:
        List of successfully generated PDF paths
    """
    pdfs = []
    for filename in os.listdir(outputs_dir):
        if filename.endswith(".docx"):
            docx_path = os.path.join(outputs_dir, filename)
            try:
                pdf_path = export_to_pdf(docx_path)
                pdfs.append(pdf_path)
            except Exception as e:
                print(f"Failed to convert {filename}: {e}")
    return pdfs
