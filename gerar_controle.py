import argparse
import re
import shutil
import sys
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
from xml.etree import ElementTree as ET

from docx import Document
from openpyxl import load_workbook


BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
TEMPLATE_DOCX = BASE_DIR / "modelo_controle.docx"
DEFAULT_OUTPUT_NAME = "controle_preenchido.docx"

TYPE_LABELS = ["RESTR.", "LTS", "CONVAL", "LIC. COMP."]
PLACE_LABELS = ["CASA", "QUARTEL"]


def text(value):
    return "" if value is None else str(value).strip()


def uppercase(value):
    return text(value).upper()


def to_datetime(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value.strip():
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(value.strip(), fmt)
            except ValueError:
                pass
    return None


def format_date(value):
    date = to_datetime(value)
    return date.strftime("%d/%m/%Y") if date else text(value)


def binary_options(value):
    selected = uppercase(value)
    if selected == "SIM":
        return "(X) SIM\n( ) NÃO"
    return "( ) SIM\n(X) NÃO"


def restriction_type(value):
    selected = uppercase(value).replace("REST", "RESTR").rstrip(".")
    aliases = {
        "RESTR": "RESTR.",
        "LTS": "LTS",
        "CONVAL": "CONVAL",
        "LIC. COMP": "LIC. COMP.",
        "LIC COMP": "LIC. COMP.",
    }
    selected = aliases.get(selected, aliases.get(selected.replace(".", ""), selected))
    return "\n".join(
        ("(X) " if label == selected else "( ) ") + label for label in TYPE_LABELS
    )


def place_options(value):
    selected = "CASA" if uppercase(value) == "CASA" else "QUARTEL"
    return "\n".join(
        ("(X) " if label == selected else "( ) ") + label for label in PLACE_LABELS
    )


def days_text(value):
    try:
        days = int(value)
    except (TypeError, ValueError):
        return text(value)
    return f"{days} DIA" if days == 1 else f"{days} DIAS"


def set_cell_text(cell, value):
    value = "" if value is None else str(value)
    paragraph = cell.paragraphs[0] if cell.paragraphs else cell.add_paragraph()
    paragraph.alignment = 1

    if paragraph.runs:
        first_run = paragraph.runs[0]
        for run in paragraph.runs:
            run.text = ""
    else:
        first_run = paragraph.add_run()

    lines = value.split("\n") or [""]
    first_run.text = lines[0]
    for line in lines[1:]:
        first_run.add_break()
        first_run.add_text(line)

    for extra_paragraph in cell.paragraphs[1:]:
        for run in extra_paragraph.runs:
            run.text = ""


def load_records(sheet):
    records = []
    for row_number in range(10, 21):
        if not text(sheet[f"D{row_number}"].value):
            continue

        start = to_datetime(sheet[f"K{row_number}"].value)
        end = to_datetime(sheet[f"L{row_number}"].value)
        if end is None and start is not None and sheet[f"J{row_number}"].value not in (None, ""):
            end = start + timedelta(days=int(sheet[f"J{row_number}"].value) - 1)

        records.append(
            [
                uppercase(sheet[f"D{row_number}"].value),
                text(sheet[f"E{row_number}"].value),
                restriction_type(sheet[f"F{row_number}"].value),
                place_options(sheet[f"G{row_number}"].value),
                uppercase(sheet[f"H{row_number}"].value),
                uppercase(sheet[f"I{row_number}"].value),
                days_text(sheet[f"J{row_number}"].value),
                f"{format_date(start)} ATÉ {format_date(end)}",
                binary_options(sheet[f"M{row_number}"].value),
                binary_options(sheet[f"N{row_number}"].value),
            ]
        )
    return records


def fill_table(document, records):
    table = document.tables[0]
    template_row = deepcopy(table.rows[1]._tr)

    for row in list(table.rows)[1:]:
        table._tbl.remove(row._tr)

    for record in records:
        table._tbl.append(deepcopy(template_row))
        new_row = table.rows[-1]
        for cell, value in zip(new_row.cells, record):
            set_cell_text(cell, value)


def normalized(value):
    value = value.replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", value).strip()


def set_paragraph_xml_text(text_nodes, value):
    if not text_nodes:
        return
    text_nodes[0].text = value
    for node in text_nodes[1:]:
        node.text = ""


def replace_split_paragraphs(docx_path, replacements):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    ET.register_namespace("w", ns["w"])
    normalized_replacements = {
        normalized(old): replacement for old, replacement in replacements.items()
    }

    with TemporaryDirectory() as temp_dir:
        temp_dir = Path(temp_dir)
        with ZipFile(docx_path) as source:
            source.extractall(temp_dir)

        changed = 0
        for xml_path in (temp_dir / "word").glob("*.xml"):
            tree = ET.parse(xml_path)
            root = tree.getroot()
            file_changed = False

            for paragraph in root.findall(".//w:p", ns):
                text_nodes = paragraph.findall(".//w:t", ns)
                if not text_nodes:
                    continue

                current = "".join(node.text or "" for node in text_nodes)
                replacement = normalized_replacements.get(normalized(current))
                if replacement is None or current == replacement:
                    continue

                set_paragraph_xml_text(text_nodes, replacement)
                changed += 1
                file_changed = True

            if file_changed:
                tree.write(xml_path, encoding="utf-8", xml_declaration=True)

        with ZipFile(docx_path, "w", ZIP_DEFLATED) as target:
            for path in temp_dir.rglob("*"):
                if path.is_file():
                    target.write(path, path.relative_to(temp_dir).as_posix())

    return changed


def fill_document(xlsx_path, output_path):
    if not TEMPLATE_DOCX.exists():
        raise FileNotFoundError(f"Modelo DOCX não encontrado: {TEMPLATE_DOCX}")

    workbook = load_workbook(xlsx_path, data_only=True)
    sheet = workbook["controle"] if "controle" in workbook.sheetnames else workbook.active
    records = load_records(sheet)

    if not records:
        raise ValueError("Nenhum nome foi encontrado no intervalo D10:D20.")

    shutil.copyfile(TEMPLATE_DOCX, output_path)
    document = Document(output_path)
    fill_table(document, records)
    document.save(output_path)

    replacements = {
        'Pelotão: 3º CFO "A"': f"Pelotão: {text(sheet['E4'].value)}",
        "Período: 01 a 31 de maio de 2026": f"Período: {text(sheet['G4'].value)}",
        "HIGOR MACHADO MARQUES": text(sheet["G5"].value),
        "ANDERSON ALVES SILVA": text(sheet["G6"].value),
        "GEAZI DOS SANTOS RODRIGUES": text(sheet["G7"].value),
        'Cad PM - Resp. Restr./Conval./LTS do 3º CFO "A"': text(sheet["F5"].value),
        "1º Ten PM - Oficial Responsável": text(sheet["F6"].value),
        "1º Tem PM - Cmt da 1ª Cia Es": text(sheet["F7"].value),
    }
    changed = replace_split_paragraphs(output_path, replacements)
    return len(records), changed


def choose_file_with_dialog():
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except Exception as exc:
        raise RuntimeError("Tkinter não está disponível para abrir a janela de seleção.") from exc

    root = tk.Tk()
    root.withdraw()
    xlsx_path = filedialog.askopenfilename(
        title="Selecione a planilha XLSX",
        filetypes=[("Planilhas Excel", "*.xlsx"), ("Todos os arquivos", "*.*")],
    )
    if not xlsx_path:
        return None, None

    default_output = Path(xlsx_path).with_suffix("").with_name(DEFAULT_OUTPUT_NAME)
    output_path = filedialog.asksaveasfilename(
        title="Salvar DOCX preenchido como",
        initialfile=default_output.name,
        defaultextension=".docx",
        filetypes=[("Documentos Word", "*.docx")],
    )
    if not output_path:
        return None, None

    return Path(xlsx_path), Path(output_path)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Gera o controle de Restrição/Convalescença/LTS em DOCX a partir de uma planilha XLSX."
    )
    parser.add_argument("xlsx", nargs="?", help="Caminho da planilha .xlsx")
    parser.add_argument(
        "-o",
        "--output",
        help=f"Caminho do DOCX de saída. Padrão: {DEFAULT_OUTPUT_NAME} na pasta da planilha.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    used_dialog = not args.xlsx

    try:
        if args.xlsx:
            xlsx_path = Path(args.xlsx).resolve()
            output_path = (
                Path(args.output).resolve()
                if args.output
                else xlsx_path.with_name(DEFAULT_OUTPUT_NAME)
            )
        else:
            xlsx_path, output_path = choose_file_with_dialog()
            if not xlsx_path or not output_path:
                print("Operação cancelada.")
                return

        count, changed = fill_document(xlsx_path, output_path)
        message = (
            f"DOCX gerado: {output_path}\n"
            f"Registros preenchidos: {count}\n"
            f"Campos de cabeçalho/assinatura atualizados: {changed}"
        )
        print(message)

        if used_dialog:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("Controle gerado", message)
            root.destroy()
    except Exception as exc:
        if used_dialog:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Erro ao gerar DOCX", str(exc))
            root.destroy()
        raise


if __name__ == "__main__":
    main()
