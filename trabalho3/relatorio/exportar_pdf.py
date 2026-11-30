# -*- coding: utf-8 -*-
"""Atualiza os campos (sumário, listas e PAGEREF) e exporta o DOCX para PDF via Word.

Usa a automação COM do Microsoft Word instalado na máquina, sem serviços externos.
"""
import sys
from pathlib import Path

import win32com.client as win32

RAIZ = Path(__file__).resolve().parent
DOCX = RAIZ / "M3_Relatorio_Final_diego_e_equipe.docx"
PDF = RAIZ / "M3_Relatorio_Final_diego_e_equipe.pdf"


def main():
    word = win32.gencache.EnsureDispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(str(DOCX))
        # Atualiza todos os campos (sumário, listas de figuras/quadros, PAGEREF).
        for _ in range(2):
            doc.Fields.Update()
            for story in doc.StoryRanges:
                story.Fields.Update()
        doc.Repaginate()
        paginas = doc.ComputeStatistics(2)  # wdStatisticPages
        doc.SaveAs(str(DOCX), FileFormat=16)  # wdFormatDocumentDefault (.docx)
        doc.SaveAs(str(PDF), FileFormat=17)   # wdFormatPDF
        doc.Close(False)
        print(f"PDF: {PDF}")
        print(f"paginas: {paginas}")
    finally:
        word.Quit()


if __name__ == "__main__":
    main()
